"""Use a verified package to migrate or roll back the original Codex plugin slot."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from secrets import token_hex
import shutil
import subprocess
import sys
import tempfile
import time

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PACKAGE))

from wce.contracts import WCEError
from wce.own_connection_policy import atomic_write, locked, private_read, read_optional
from wce.own_identity_recovery import atomic_raw
from wce.own_update_install import (ACTIVE, REQUEST_ID, SELECTOR, UpdateInstaller, cli, install,
                                    installed, require, verify_installation, verify_package,
                                    verify_launch_modes)
from wce.own_updates import check
from wce.website_release import SHA, VERSION


def active(run, selector=None):
    rows = installed(run('list'))
    require(len(rows)==1 and SELECTOR.fullmatch(rows[0]['pluginId'])
            and (selector is None or rows[0]['pluginId']==selector), 'UPDATE_INSTALLED_VERSION_CHANGED')
    return rows[0]


def website_check(version):
    return check(version,website_only=True)


def migrate(version, revision, selector=None, *, run=cli, package=PACKAGE):
    require(VERSION.fullmatch(version) and SHA.fullmatch(revision), 'UPDATE_TARGET_INVALID')
    row = active(run,selector)
    previous, selector = row['version'], row['pluginId']
    state = UpdateInstaller(previous,run=run).status()
    if state['state'] in ACTIVE | {'INSTALL_UNKNOWN','INSTALLED_RELOAD_REQUIRED'}:
        return state
    advertised = website_check(previous)
    require(advertised.get('release_transport')=='website'
            and advertised.get('latest_version')==version
            and advertised.get('advertised_revision')==revision,'UPDATE_ADVERTISEMENT_CHANGED')
    manifest = advertised['package_manifest_sha256']
    verify_package(package,version,manifest)
    verify_launch_modes(package)
    if previous == version:
        verify_installation(version,selector,manifest,{'installed':[row]})
        return {'state':'INSTALLED','version':version,'plugin_id':selector}

    def prepared(target, identity, folder, progress):
        require((target,identity)==(version,revision),'UPDATE_ADVERTISEMENT_CHANGED')
        target = folder/'plugins'/'wechat-ecosystem'
        shutil.copytree(package,target)
        progress('VERIFYING')
        verify_package(target,version,manifest)
        return target,manifest

    worker=UpdateInstaller(previous,run=run,download=prepared,checker=website_check)
    request=token_hex(16)
    result=worker.start(version,revision,request)
    while result.get('request_id')==request and result['state'] in ACTIVE:
        time.sleep(.25)
        result=worker.status(request)
    return result


def rollback(version, request, selector=None, *, run=cli):
    require(VERSION.fullmatch(version) and REQUEST_ID.fullmatch(request),'UPDATE_TARGET_INVALID')
    slot=active(run,selector)
    selector=slot['pluginId']
    service=UpdateInstaller(slot['version'],run=run)
    with locked(service.root/'worker.lock',nonblocking=True,existing=True):
        receipt=service._receipt()
        record=service.root/('website-rollback-'+request+'.json')
        saved=read_optional(record)
        if saved:
            require(saved.get('version')==version and saved.get('plugin_id')==selector,
                    'UPDATE_TARGET_INVALID')
            if saved['state']=='INSTALL_UNKNOWN' and slot['version']!=version:
                # The previous downgrade may have been interrupted. Never
                # replay that switch without an independently resolved outcome.
                return saved
            verify_installation(version,selector,saved['manifest_sha256'],{'installed':[slot]})
            return finish_rollback(service.root,record,saved,receipt)
        require(receipt.get('request_id')==request and receipt.get('website_install') is True
                and receipt.get('state')=='INSTALLED_RELOAD_REQUIRED'
                and receipt.get('version')==slot['version'],
                'UPDATE_INSTALL_RECEIPT_INVALID')
        previous=receipt['previous_launch']
        require(previous['version']==version and SHA.fullmatch(previous['manifest']),
                'UPDATE_INSTALL_RECEIPT_INVALID')
        manifest=receipt['manifest_sha256']
        verify_installation(slot['version'],selector,manifest,{'installed':[slot]})
        revision=receipt['revision']
        require(SHA.fullmatch(revision),'UPDATE_INSTALL_RECEIPT_INVALID')
        stage=service.root/(slot['version']+'-'+revision)
        verified=read_optional(stage/'verified.json') or {}
        require(verified.get('manifest')==manifest and verify_folder(verified.get('folder')),
                'UPDATE_STAGE_INVALID')
        original=stage/verified['folder']/'previous'
        verify_package(original,version,previous['manifest'])
        base={'request_id':request,'version':version,'plugin_id':selector,
              'manifest_sha256':previous['manifest']}
        folder=Path(tempfile.mkdtemp(prefix='website-rollback-',dir=service.root))
        switching=False

        def progress(state, **_):
            nonlocal switching
            if state=='INSTALLING':
                switching=True
                atomic_write(record,base|{'state':'INSTALL_UNKNOWN'})

        try:
            install(slot['version'],version,original,previous['manifest'],service.registry,folder,progress,
                    run=run,website=True,expected_previous=manifest,rollback_switch=True)
        except (WCEError,OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
            if switching:
                value=base|{'state':'INSTALL_UNKNOWN','code':getattr(error,'code','UPDATE_OPERATION_FAILED')}
                atomic_write(record,value)
                return value
            raise

        return finish_rollback(service.root,record,base,receipt)


def finish_rollback(root, record, state, receipt):
    # Keep the original forward receipt and clear only that request from
    # the current view. Re-entry after the CLI switch is readback-only.
    status=root/'status.json'
    matches=receipt.get('request_id')==state['request_id']
    if matches:
        raw=private_read(status)[0]
        backup=root/('retained-'+sha256(raw).hexdigest()+'.json')
        if not os.path.lexists(backup):
            atomic_raw(backup,raw,None,exclusive=True)
        else:
            require(private_read(backup)[0]==raw,'UPDATE_HISTORY_CHANGED')
    value=dict(state,state='ROLLED_BACK')
    value.pop('code',None)
    atomic_write(record,value)
    if matches:
        atomic_write(status,{'state':'IDLE'})
    return value


def verify_folder(value):
    return (type(value) is str and value.startswith('release-')
            and value.isascii() and value[len('release-'):].replace('_','').isalnum())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--migrate',metavar='VERSION')
    action.add_argument('--rollback',metavar='VERSION')
    parser.add_argument('--revision')
    parser.add_argument('--request-id')
    parser.add_argument('--plugin-id')
    args=parser.parse_args()
    if ((args.migrate and (not args.revision or args.request_id))
            or (args.rollback and (args.revision or not args.request_id))):
        parser.error('Specify the signed revision for migrate, or the original request ID for rollback.')
    try:
        require(sys.platform=='darwin' and platform.machine()=='arm64','UPDATE_PLATFORM_UNSUPPORTED')
        if args.migrate:
            result=migrate(args.migrate,args.revision,args.plugin_id)
        else:
            result=rollback(args.rollback,args.request_id,args.plugin_id)
    except (WCEError,OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as error:
        result={'state':'FAILED','code':getattr(error,'code','UPDATE_OPERATION_FAILED')}
    fields=('state','version','plugin_id','request_id','code','downloaded','total')
    print(json.dumps({key:result[key] for key in fields if key in result}))
    return 0 if result['state'] in ('INSTALLED','INSTALLED_RELOAD_REQUIRED','ROLLED_BACK') else 1


if __name__=='__main__':
    raise SystemExit(main())

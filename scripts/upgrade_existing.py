"""Run a verified release's updater for an existing Codex marketplace slot."""
import argparse
import json
from pathlib import Path
from secrets import token_hex
import subprocess
import sys
import time

PACKAGE = Path(__file__).resolve().parents[1] / 'plugins' / 'wechat-ecosystem'
sys.path.insert(0, str(PACKAGE))

from wce.contracts import WCEError
from wce.own_update_install import (ACTIVE, SELECTOR, UpdateInstaller, cli, installed,
                                    require, verify_installation, verify_package)
from wce.own_updates import OID, VERSION, check


def active_slot(plugin_id, run):
    require(SELECTOR.fullmatch(plugin_id), 'UPDATE_TARGET_INVALID')
    active = installed(run('list'))
    require(len(active) == 1 and active[0]['pluginId'] == plugin_id, 'UPDATE_INSTALLED_VERSION_CHANGED')
    return active


def inspect(plugin_id, request_id=None, *, run=cli, installer=UpdateInstaller):
    version = active_slot(plugin_id, run)[0]['version']
    result = installer(version, run=run).status(request_id)
    # This process can verify a disk installation, not which tool another host loaded.
    state = 'INSTALLED' if result['state'] == 'LOADED' else result['state']
    return dict(result, state=state, installed_version=version)


def upgrade(plugin_id, version, *, expected_revision=None, run=cli, checker=check, installer=UpdateInstaller):
    require(VERSION.fullmatch(version)
            and (expected_revision is None or OID.fullmatch(expected_revision)), 'UPDATE_TARGET_INVALID')
    active = active_slot(plugin_id, run)
    previous = active[0]['version']
    service = installer(previous, checker=checker, run=run)
    current = service.status()
    if current['state'] in ACTIVE | {'INSTALL_UNKNOWN'}:
        return current
    advertised = checker(previous)
    require(advertised.get('state') != 'CHECK_UNAVAILABLE', 'UPDATE_CHECK_UNAVAILABLE')
    require(advertised.get('latest_version') == version
            and (expected_revision is None or advertised.get('advertised_revision') == expected_revision),
            'UPDATE_ADVERTISEMENT_CHANGED')
    manifest = advertised['package_manifest_sha256']
    verify_package(PACKAGE, version, manifest)
    if previous == version:
        verify_installation(version, plugin_id, manifest, {'installed': active})
        return {'state': 'INSTALLED', 'version': version}
    request_id = token_hex(16)
    result = service.start(version, advertised['advertised_revision'], request_id)
    if result.get('request_id') != request_id:
        return result
    while result['state'] in ACTIVE:
        time.sleep(.25)
        result = service.status(request_id)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin-id', required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--version')
    action.add_argument('--status', action='store_true')
    parser.add_argument('--request-id', help='read this previous update receipt with --status')
    parser.add_argument('--expected-revision', help='require the fixed git commit of the target release')
    args = parser.parse_args()
    if args.request_id and not args.status:
        parser.error('--request-id requires --status')
    if args.expected_revision and args.status:
        parser.error('--expected-revision requires --version')
    try:
        if args.status:
            result = inspect(args.plugin_id, args.request_id)
        else:
            result = upgrade(args.plugin_id, args.version, expected_revision=args.expected_revision)
    except (WCEError, OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        result = {'state': 'FAILED', 'code': getattr(error, 'code', 'UPDATE_OPERATION_FAILED')}
        exit_code = 1
    else:
        exit_code = 0 if args.status or result['state'] in ('INSTALLED', 'INSTALLED_RELOAD_REQUIRED') else 1
    fields = ('state', 'version', 'installed_version', 'code', 'request_id', 'downloaded', 'total')
    print(json.dumps({key: result[key] for key in fields if key in result}))
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())

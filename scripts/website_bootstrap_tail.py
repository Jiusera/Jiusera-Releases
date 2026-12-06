"""Appended to the exact portable website verifier by build_website_bootstrap.py."""
import argparse
from pathlib import Path, PurePosixPath
import platform
import stat
import sys
import tempfile
from zipfile import BadZipFile, ZipFile


def bootstrap_archive(row, work):
    target=work/'release.zip'
    digest=sha256()
    received=0
    with opener().open(Request(row['asset_url'],headers={'Accept-Encoding':'identity'}),timeout=30) as response:
        if (response.status!=200 or response.headers.get('Content-Encoding','identity').lower()!='identity'):
            raise WebsiteReleaseError('UPDATE_DOWNLOAD_RESPONSE_INVALID')
        with target.open('xb') as output:
            while block:=response.read1(256*1024):
                received+=len(block)
                if received>row['size']:
                    raise WebsiteReleaseError('UPDATE_ASSET_SIZE_MISMATCH')
                digest.update(block)
                output.write(block)
    if received!=row['size'] or digest.hexdigest()!=row['sha256']:
        raise WebsiteReleaseError('UPDATE_ASSET_HASH_MISMATCH')
    return target


def bootstrap_extract(archive, row, work):
    prefix=PLUGIN+'/'
    manifest=prefix+'package-manifest.json'
    with ZipFile(archive) as zipped:
        entries=zipped.infolist()
        actual={entry.filename for entry in entries}
        if (len(entries)!=row['payload_count']+1 or len(entries)!=len(actual) or manifest not in actual
                or sum(entry.file_size for entry in entries)>MAX_ASSET):
            raise WebsiteReleaseError('UPDATE_ARCHIVE_INVALID')
        raw=zipped.read(manifest)
        if sha256(raw).hexdigest()!=row['package_manifest_sha256']:
            raise WebsiteReleaseError('UPDATE_MANIFEST_MISMATCH')
        description=json.loads(raw)
        files=description['files']
        if (description['schema']!=1 or type(files) is not dict or len(files)!=row['payload_count']
                or actual!={manifest,*(prefix+name for name in files)}):
            raise WebsiteReleaseError('UPDATE_ARCHIVE_INVALID')
        package=work/PLUGIN
        for entry in entries:
            name=entry.filename.removeprefix(prefix)
            relative=PurePosixPath(name)
            mode=entry.external_attr>>16
            if (relative.is_absolute() or not relative.parts or relative.as_posix()!=name
                    or '..' in relative.parts or '\\' in name or not stat.S_ISREG(mode) or mode&0o7000):
                raise WebsiteReleaseError('UPDATE_ARCHIVE_INVALID')
            data=zipped.read(entry)
            if entry.filename!=manifest and sha256(data).hexdigest()!=files[name]:
                raise WebsiteReleaseError('UPDATE_PAYLOAD_MISMATCH')
            path=package/relative
            path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with path.open('xb') as output:
                output.write(data)
            path.chmod(0o700 if mode&0o111 else 0o600)
    return package


def bootstrap_main():
    parser=argparse.ArgumentParser(description='Verify the official Jiusera update and retain the original Codex slot.')
    parser.add_argument('--version',required=True)
    parser.add_argument('--plugin-id')
    args=parser.parse_args()
    try:
        if sys.platform!='darwin' or platform.machine()!='arm64':
            raise WebsiteReleaseError('UPDATE_PLATFORM_UNSUPPORTED')
        if not VERSION.fullmatch(args.version):
            raise WebsiteReleaseError('UPDATE_TARGET_INVALID')
        row,revision=read()
        if row['version']!=args.version:
            raise WebsiteReleaseError('UPDATE_ADVERTISEMENT_CHANGED')
        with tempfile.TemporaryDirectory(prefix='jiusera-website-') as directory:
            work=Path(directory)
            package=bootstrap_extract(bootstrap_archive(row,work),row,work)
            command=[sys.executable,'-I','-B',str(package/'scripts'/'website_update.py'),
                     '--migrate',args.version,'--revision',revision]
            if args.plugin_id:
                command+=['--plugin-id',args.plugin_id]
            return subprocess.run(command,check=False).returncode
    except (WebsiteReleaseError,OSError,HTTPException,ValueError,KeyError,TypeError,BadZipFile) as error:
        print(json.dumps({'state':'FAILED','code':getattr(error,'code','UPDATE_BOOTSTRAP_UNAVAILABLE')}))
        return 1


if __name__=='__main__':
    raise SystemExit(bootstrap_main())

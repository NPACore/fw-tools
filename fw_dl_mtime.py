#!/usr/bin/env python3
"""
Download a file from flywheel and set mod time to match server
Useful for Make pipelines.


..code :: Makefile

    all: .fw/config.yaml.upload

    config.yaml:
    	fw_dl_mtime --uri fw://grp/proj/files/$(notdir $@) -o $@
    .fw/%.upload: %
    	# TODO: touch mtime $@ if fw is up-to-date
    	fw upload $< fw://grp/proj
    	date > $@

"""

import argparse
import os
import sys
import shutil
from datetime import datetime

import flywheel


def parse_args() -> argparse.ArgumentParser:
    """Read fw dl arguments.
    @return args environment"""
    parser = argparse.ArgumentParser(description="Process Flywheel project files.")

    # Define arguments
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Where to save the file locally. If ommited, will print datetime of file on server",
    )
    parser.add_argument(
        "--project",
        "-p",
        type=str,
        help="Flywheel project name (supports regular expressions).",
    )
    parser.add_argument(
        "--remotefile",
        "-f",
        type=str,
        help="Name of the file in the Flywheel project (supports regular expressions).",
    )
    parser.add_argument(
        "--uri",
        "-u",
        type=str,
        help="Flywheel URI (e.g., fw://group/project/files/myfile.txt) to use instead of project and remote file.",
    )

    # Parse arguments
    args = parser.parse_args()

    # Validation: Ensure either --uri or both --project and --remotefile are provided
    if not args.uri and (not args.project or not args.remotefile):
        parser.error(
            "You must provide either --uri or both --project and --remotefile."
        )

    return args


def find_file(project: str, fname: str, uri: str | None = None) -> flywheel.File:
    """
    Find a file object
    """
    fw = flywheel.Client()
    if uri:
        fwfile = fw.get(uri)
    else:
        uri = f"project.label=~{project},name=~{fname}"
        fwfile = fw.files.find_one(uri)
    if not fwfile:
        raise Exception(f"Could not find file using {uri}")
    return fwfile


def isdiff(file1: str, file2: str) -> bool:
    """
    use 'diff' command line tool instead of reading both files in python
    exit status is non-zero when files are different or one is missing

    >>> isdiff("fw_dl_mtime.py", "fw_dl_mtime.py")
    False
    >>> isdiff("fw_dl_mtime.py", "pyproject.toml")
    True
    """
    res = os.system(f'diff -q "{file1}" "{file2}"')
    return res > 0

#Action = str # WRITE, UPDATE, IGNORE
#def do_what(fwtime, localmtime, isdiff) -> Action:

def download_time(fwfile: flywheel.File, local_dl: str | None, overwrite=True) -> datetime:
    """
    Download, update, or reset mtime for a specific file.
    @param fwfile remote file object
    @param local_dl where to save file. if None will only report mtime of fwfile. otherwise will overwrite if fw is newer
    @param overwrite replace local with remove when newer but files differ
    @return mod timestamp of remote fwfile
    """
    fw_mtime = fwfile.created
    if not local_dl:
        return fw_mtime

    if os.path.isfile(local_dl):
        local_mtime = os.path.getmtime(local_dl)
        local_mtime = datetime.fromtimestamp(cmp_mtime)
        if local_mtime < fw_mtime:
            with tempfile.NamedTemporaryFile() as temp_file
                fwfile.download(temp_file)
                os.utime(temp_file, (fw_mtime, fw_mtime))
                if overwrite or isdiff(temp_file, local_dl):
                    shutil.copy2(temp_file, local_dl)
                else:
                    print(f"WARNING: {fwfile.name} newer ({fw_mtime}) but {local_dl} ({local_mtime}) is different. Not overwriting local with remote.")
        else:
            print(
                f"WARNING: '{local_dl}' ({local_mtime}) newer than fw file ({fw_mtime}). Not overwriting local with remote. Use 'fw download' if you wnat remote file",
                file=sys.stderr,
            )


    fwfile.download(local_dl)
    os.utime(local_dl, (fw_mtime, fw_mtime))


def fw_dl_mtime():
    """
    Run fw_dl_mtime. parse_args + download_time. prints fwfile mtime to stdout.
    """
    args = parse_args()

    fwfile = find_file(args.project, args.fname, args.uri)
    mtime = download_time(fwfile, args.output)
    print(mtime.strftime("%Y %T"))


if __name__ == "__main__":
    fw_dl_mtime()

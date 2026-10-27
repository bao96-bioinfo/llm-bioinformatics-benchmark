#!/usr/bin/env python3
"""Execute notebook code in a fresh Python process without opening a listener.

This verifies sequential Python-cell execution, not Jupyter server/kernel startup.
No notebook magics are supported. Paid-call switches stay at their saved defaults.
"""

import argparse
import contextlib
import io
import os
from pathlib import Path
import traceback
import nbformat

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('IPYTHONDIR',str(ROOT/'data/runtime/ipython'))
Path(os.environ['IPYTHONDIR']).mkdir(parents=True,exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mpl-cache'))
import IPython.display
from IPython.core.interactiveshell import InteractiveShell


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    notebook=nbformat.read(args.notebook,as_version=4)
    nbformat.validate(notebook)
    os.chdir(ROOT)
    namespace={'__name__':'__main__'}
    shell=InteractiveShell.instance()
    count=0
    for cell in notebook.cells:
        if cell.cell_type!='code':continue
        count+=1;cell.execution_count=count;cell.outputs=[]
        stdout,stderr=io.StringIO(),io.StringIO()
        def flush():
            for name,stream in [('stdout',stdout),('stderr',stderr)]:
                if stream.getvalue():
                    cell.outputs.append(nbformat.v4.new_output('stream',name=name,text=stream.getvalue()))
                    stream.seek(0);stream.truncate(0)
        def capture(*objects,**kwargs):
            flush()
            for obj in objects:
                data,metadata=shell.display_formatter.format(obj)
                cell.outputs.append(nbformat.v4.new_output('display_data',data=data,metadata=metadata))
        IPython.display.display=capture
        namespace['display']=capture
        try:
            with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                exec(compile(cell.source,f'<notebook cell {count}>','exec'),namespace)
        except Exception as error:
            flush()
            cell.outputs.append(nbformat.v4.new_output('error',ename=type(error).__name__,evalue=str(error),traceback=traceback.format_exc().splitlines()))
            args.output.parent.mkdir(parents=True,exist_ok=True);nbformat.write(notebook,args.output)
            raise
        flush()
    notebook.metadata['ai4de']['validation']='Sequential code cells executed in a fresh interpreter; no Jupyter kernel/server test.'
    nbformat.validate(notebook)
    args.output.parent.mkdir(parents=True,exist_ok=True);nbformat.write(notebook,args.output)
    print(f'Executed {count} code cells with no errors; saved {args.output}')


if __name__=='__main__':main()

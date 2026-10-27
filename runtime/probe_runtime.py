"""Runs inside the restricted container; fixture output is not research data."""
import json
import os
from pathlib import Path
import subprocess
import sys

result=subprocess.run(['Rscript','--vanilla',str(Path(__file__).with_name('check_runtime.R'))],capture_output=True,text=True,check=True)
report=json.loads(result.stdout)

def denied(path):
    try:
        Path(path).write_text('software probe only')
    except OSError:
        return True
    return False

interfaces={p.name:int((p/'flags').read_text().strip(),16) for p in Path('/sys/class/net').iterdir() if p.is_dir()}
routes=set()
for line in Path('/proc/net/route').read_text().splitlines()[1:]:
    fields=line.split()
    if fields and fields[0]!='lo' and int(fields[3],16)&1:
        routes.add(fields[0])
for line in Path('/proc/net/ipv6_route').read_text().splitlines():
    fields=line.split()
    if fields and fields[-1]!='lo' and int(fields[-2],16)&1:
        routes.add(fields[-1])
report.update({'uid':os.getuid(),'network_interfaces':sorted(interfaces),
               'interface_flags':interfaces,'up_network_interfaces':sorted(name for name,flags in interfaces.items() if flags&1),
               'nonloopback_routes':sorted(routes),
               'input_write_denied':denied('/input/marker.txt'),'root_write_denied':denied('/ai4de-probe.txt'),
               'hidden_reference_visible':Path(sys.argv[1]).exists(),
               'work_write_succeeded':not denied('/work/probe-write.txt'),
               'purpose':'software_runtime_probe_not_scientific_results','R_stderr':result.stderr})
print(json.dumps(report,indent=2))

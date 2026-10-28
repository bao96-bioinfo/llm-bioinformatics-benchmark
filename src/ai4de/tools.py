"""The same bounded file tools and restricted analysis execution for all CLIs."""

from pathlib import Path
import re
import subprocess
import uuid

from .artifacts import safe_path, sha256_file
from .runtime import restricted_command, validate_image_reference


def _text(value):
    return value.decode(errors='replace') if isinstance(value,bytes) else value or ''


class TaskTools:
    def __init__(self, input_dir, work_dir, runtime):
        self.input_dir, self.work_dir = Path(input_dir).resolve(), Path(work_dir).resolve()
        self.runtime = runtime

    def _path(self, path, write=False):
        parts = Path(path).parts
        if len(parts) < 2 or parts[0] not in ('input', 'work') or (write and parts[0] != 'work'):
            raise ValueError('Paths must name files under input/ or work/; only work/ is writable')
        return safe_path(self.input_dir if parts[0] == 'input' else self.work_dir, str(Path(*parts[1:])))

    def dispatch(self, action):
        name = action['action']
        if name == 'list_files':
            files = []
            for prefix, root in (('input', self.input_dir), ('work', self.work_dir)):
                for p in sorted(root.rglob('*')):
                    if p.is_file() and not p.is_symlink():
                        safe_path(root, p.relative_to(root))
                        files.append({'path': prefix + '/' + p.relative_to(root).as_posix(), 'bytes': p.stat().st_size})
            return {'files': files}
        if name == 'read_file':
            path = self._path(action['path'])
            offset, limit = action.get('offset', 0), action.get('limit', 200)
            if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 1000:
                raise ValueError('Invalid offset/limit')
            contains = action.get('contains')
            if contains is not None and not isinstance(contains, str):
                raise ValueError('contains must be a string or null')
            lines, count, used, exhausted = [], 0, 0, True
            with path.open() as stream:
                for number, line in enumerate(stream):
                    if contains and number and contains not in line:
                        continue
                    count += 1
                    if count <= offset:
                        continue
                    if len(lines) >= limit or used + len(line.encode()) > 200_000:
                        if not lines:
                            raise ValueError('A single line exceeds the read limit')
                        exhausted = False
                        break
                    lines.append(line.rstrip('\n')); used += len(line.encode())
            return {'path': action['path'], 'text': '\n'.join(lines),
                    'next_offset': None if exhausted else offset + len(lines), 'sha256': sha256_file(path)}
        if name == 'write_file':
            path = self._path(action['path'], write=True)
            content = action['content']
            if not isinstance(content, str) or len(content.encode()) > 2_000_000:
                raise ValueError('File content must be text within the 2 MB write limit')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            return {'path': action['path'], 'sha256': sha256_file(path)}
        if name == 'run_code':
            return self._run(action)
        raise ValueError('Unknown shared tool action')

    def _run(self, action):
        image = self.runtime.get('container_image', '')
        validate_image_reference(image)
        path = self._path(action['path'], write=True)
        engine = {'.R': 'Rscript', '.py': 'python3'}.get(path.suffix)
        if engine is None or not path.is_file():
            raise ValueError('run_code requires a saved .R or .py file')
        args = action.get('args', [])
        if not isinstance(args, list) or any(not isinstance(x, str) for x in args):
            raise ValueError('Code arguments must be a list of strings')
        name = 'ai4de-' + uuid.uuid4().hex
        command = restricted_command(image,self.input_dir,self.work_dir,name,
                                     [engine,'/work/'+path.relative_to(self.work_dir).as_posix(),*args])
        track_outputs = self.runtime.get('protocol', {}).get('suite') == 'capability'
        before = self._work_snapshots() if track_outputs else {}
        code_hash = sha256_file(path)
        result = {'code_path':action['path'],'code_sha256':code_hash,'container_image':image}
        try:
            process = subprocess.run(command, capture_output=True, text=True, timeout=self.runtime.get('code_timeout_seconds', 600))
            result.update({'returncode':process.returncode,'stdout':process.stdout,'stderr':process.stderr})
        except subprocess.TimeoutExpired as exc:
            result.update({'returncode':None,'error':'code_timeout','stdout':_text(exc.stdout),'stderr':_text(exc.stderr)})
        except OSError as exc:
            result.update({'returncode':None,'error':'code_launch_error','infrastructure_error':'code_launch_error',
                           'stdout':'','stderr':str(exc)})
        finally:
            # Cleanup must never replace the primary run's output or error.
            try:
                cleanup=subprocess.run(['docker','rm','-f',name],capture_output=True,text=True,timeout=15)
                absent=(cleanup.returncode==1 and re.search(r'No such container:\s*'+re.escape(name)+r'(?:\s|$)',_text(cleanup.stderr)))
                status='removed' if cleanup.returncode==0 else ('already_absent' if absent else 'failed')
                result['cleanup']={'status':status,'returncode':cleanup.returncode,
                                   'stdout':_text(cleanup.stdout),'stderr':_text(cleanup.stderr)}
            except (OSError,subprocess.TimeoutExpired) as exc:
                result['cleanup']={'status':'failed','error':type(exc).__name__,'message':str(exc),
                                   'stdout':_text(getattr(exc,'stdout',None)),'stderr':_text(getattr(exc,'stderr',None))}
            if result['cleanup']['status']=='failed':
                result.setdefault('infrastructure_error','container_cleanup_failed')
        if track_outputs and result.get('returncode') == 0 and not result.get('infrastructure_error'):
            after = self._work_snapshots()
            changed = {n:s for n,s in after.items() if before.get(n) != s}
            result['produced_files'] = {n:s['sha256'] for n,s in changed.items()}
            result['output_write_evidence'] = {n:{'before':before.get(n),'after':s} for n,s in changed.items()}
            result['output_evidence_scope'] = 'Content or filesystem write-metadata changes during execution; not semantic validation of the analysis code.'
        return result

    def _work_snapshots(self):
        hashes = {}
        for path in sorted(self.work_dir.rglob('*')):
            relative = path.relative_to(self.work_dir).as_posix()
            safe_path(self.work_dir, relative)
            if path.is_file():
                info = path.stat()
                hashes['work/'+relative] = {'sha256':sha256_file(path), 'mtime_ns':info.st_mtime_ns,
                    'ctime_ns':info.st_ctime_ns, 'inode':info.st_ino, 'size':info.st_size}
        return hashes

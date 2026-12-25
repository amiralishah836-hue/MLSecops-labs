"""Build four teaching images and verify the final container. Python stdlib only."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET


def command(*args, timeout=900):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT, timeout=timeout)


def main():
    out = Path('reports/docker')
    out.mkdir(parents=True, exist_ok=True)
    suite = ET.Element('testsuite', name='docker-lab02')
    results = []
    run_id = os.getenv('CI_JOB_ID') or uuid.uuid4().hex[:10]
    container = 'mlsecops-lab02-' + run_id

    def check(name, action):
        case = ET.SubElement(suite, 'testcase', name=name, classname='lab02.container')
        start = time.monotonic()
        try:
            action()
        except Exception as exc:
            ET.SubElement(case, 'failure', message=str(exc)[:1000]).text = str(exc)
            results.append({'check': name, 'passed': False, 'error': str(exc)})
            raise
        else:
            results.append({'check': name, 'passed': True})
        finally:
            case.set('time', f'{time.monotonic() - start:.3f}')

    def require(value, message):
        if not value:
            raise AssertionError(message)

    try:
        version = command('docker', 'version', '--format', '{{json .}}', timeout=30)
        (out / 'docker-version.json').write_text(version)
        sizes = []
        for variant, dockerfile in [('bad', 'Dockerfile.bad'), ('improved', 'Dockerfile.improved'), ('multistage', 'Dockerfile.multistage'), ('final', 'Dockerfile')]:
            image = f'mlsecops-lab02:{variant}-{run_id}'

            def build():
                with (out / f'build-{variant}.log').open('w') as log:
                    subprocess.run(['docker', 'build', '--progress=plain', '-f', dockerfile, '-t', image, '.'], stdout=log, stderr=subprocess.STDOUT, check=True, timeout=900)

            check('build_' + variant, build)
            inspected = json.loads(command('docker', 'image', 'inspect', image))[0]
            sizes.append({'variant': variant, 'image_id': inspected['Id'], 'architecture': inspected['Architecture'], 'bytes': inspected['Size']})
            if variant == 'final':
                final_image = image
                (out / 'image-inspect.json').write_text(json.dumps(inspected, indent=2))
        with (out / 'sizes.csv').open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=['variant', 'image_id', 'architecture', 'bytes'])
            writer.writeheader()
            writer.writerows(sizes)
        (out / 'history.txt').write_text(command('docker', 'history', '--no-trunc', final_image))
        command('docker', 'run', '-d', '--name', container, '--read-only', '--tmpfs', '/tmp:rw,noexec,nosuid,size=16m', '--cap-drop=ALL', '--security-opt', 'no-new-privileges', final_image)

        def health():
            for _ in range(60):
                state = json.loads(command('docker', 'inspect', container))[0]['State']
                if state.get('Health', {}).get('Status') == 'healthy':
                    return
                require(state['Running'], 'Application exited before becoming healthy')
                time.sleep(1)
            raise AssertionError('Container did not become healthy in 60 seconds')

        check('healthcheck_healthy', health)
        payload = json.loads(command('docker', 'exec', container, 'python', '-c', "import json,urllib.request; print(json.dumps({p: json.load(urllib.request.urlopen('http://127.0.0.1:8000'+p, timeout=3)) for p in ['/', '/health']}))"))
        check('http_contract', lambda: require(payload['/health'].get('status') == 'healthy' and bool(payload['/'].get('message')), 'Unexpected root or health payload'))
        uid = int(command('docker', 'exec', container, 'python', '-c', "import os; print(os.stat('/proc/1').st_uid)"))
        check('pid1_non_root', lambda: require(uid != 0, 'PID 1 runs as root'))
        runtime = json.loads(command('docker', 'inspect', container))[0]
        check('same_image_id', lambda: require(runtime['Image'] == sizes[-1]['image_id'], 'Running container uses a different image'))
        forbidden = json.loads(command('docker', 'exec', container, 'python', '-c', "import json,pathlib; print(json.dumps([str(p) for p in pathlib.Path('/app').rglob('*') if p.name in ['.git','.env','.venv']]))"))
        check('no_local_files_in_app', lambda: require(not forbidden, 'Local files included: ' + str(forbidden)))
        (out / 'http.json').write_text(json.dumps(payload, indent=2))
        (out / 'runtime.json').write_text(json.dumps({'uid_pid1': uid, 'image_id': runtime['Image'], 'read_only': runtime['HostConfig']['ReadonlyRootfs'], 'health': runtime['State']['Health']['Status']}, indent=2))
    except Exception as exc:
        # Setup failures also produce a red JUnit result and a non-zero exit code.
        if not results or results[-1]['passed']:
            ET.SubElement(ET.SubElement(suite, 'testcase', name='execution', classname='lab02.container'), 'failure', message=str(exc)[:1000]).text = str(exc)
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        for suffix, args in [('container.log', ['logs', container]), ('container-inspect.json', ['inspect', container])]:
            proc = subprocess.run(['docker', *args], capture_output=True, text=True)
            (out / suffix).write_text(proc.stdout + proc.stderr)
        subprocess.run(['docker', 'rm', '-f', container], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        suite.set('tests', str(len(suite)))
        suite.set('failures', str(sum(1 for c in suite if c.find('failure') is not None)))
        ET.ElementTree(suite).write(out / 'junit.xml', encoding='utf-8', xml_declaration=True)
        (out / 'summary.json').write_text(json.dumps({'commit': os.getenv('CI_COMMIT_SHA'), 'pipeline': os.getenv('CI_PIPELINE_URL'), 'checks': results}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

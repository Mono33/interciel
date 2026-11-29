"""Separate listening derivative. Never modify a captured clip."""
import hashlib
import json
import math
import subprocess
import wave
from pathlib import Path
from providers import StudioError

PROFILE = {'version': 1, 'integratedLUFS': -19, 'truePeakDBTP': -1.5, 'LRA': 11, 'sampleRate': 48000, 'channels': 1, 'gapSeconds': 0.4}


def run(args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-y', *args], capture_output=True, check=True, timeout=120)


def normalize(source, target):
    options = 'I=-19:TP=-1.5:LRA=11'
    measured = run(['-i', str(source), '-af', 'loudnorm='+options+':print_format=json', '-f', 'null', '-']).stderr.decode()
    stats = json.loads(measured[measured.rfind('{'):measured.rfind('}')+1])
    if all(math.isfinite(float(stats[k])) for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset')):
        options += ':measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true'.format(**stats)
        filters = 'loudnorm='+options
    else:
        # Silence has no finite loudness. Retain it without amplification.
        filters = 'anull'
    run(['-v','error','-i',str(source),'-af',filters,'-ar','48000','-ac','1','-c:a','pcm_s16le',str(target)])
    return stats


def balanced_mix(sources, temp):
    temp = Path(temp)
    assembled = temp/'balanced-assembled.wav'
    report = {'profile': PROFILE, 'clips': []}
    with wave.open(str(assembled), 'wb') as out:
        out.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        for i, source in enumerate(sources):
            dest = temp/f'balanced-{i}.wav'
            stats = normalize(source, dest)
            report['clips'].append({'file':source.name,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'before':stats})
            with wave.open(str(dest), 'rb') as clip: out.writeframes(clip.readframes(clip.getnframes()))
            out.writeframes(b'\0'*38400)
    final = temp/'listening-balanced.wav'
    normalize(assembled, final)
    raw = run(['-i',str(final),'-af','loudnorm=I=-19:TP=-1.5:LRA=11:print_format=json','-f','null','-']).stderr.decode()
    report['measuredFinal'] = json.loads(raw[raw.rfind('{'):raw.rfind('}')+1])
    with wave.open(str(final),'rb') as audio:report['durationSeconds']=audio.getnframes()/audio.getframerate()
    return final, report

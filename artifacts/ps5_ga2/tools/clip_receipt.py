"""PS5_G_A2 CLIP: clip sha256s and probe, Current side checked against PS5_I's Current reel, one quarter-speed frame."""
from hashlib import sha256
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/ps5_ga2'
OLD = ROOT / 'artifacts/ps5_final'
FRAME = (1312 + 551 + 16) * 4


def load(p):
    return json.loads(Path(p).read_text())


def main():
    clips = {}
    for name in ('walk_reel_quarter.mp4', 'walk_reel.mp4'):
        path = OUT / 'clips' / name
        probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                'stream=width,height,r_frame_rate,nb_read_packets,codec_name', '-of', 'json', str(path)],
                               check=True, capture_output=True, text=True).stdout
        clips[name] = dict(sha256=sha256(path.read_bytes()).hexdigest(), probe=json.loads(probe)['streams'][0],
                           ps5i_sha256=sha256((OLD / 'clips' / name).read_bytes()).hexdigest()
                           if (OLD / 'clips' / name).exists() else None)
    cur = load(OUT / 'clips_work/current_reel_side.json')['hashes']
    old = load(OLD / 'clips_work/current_reel_side.json')['hashes']
    pro = load(OUT / 'clips_work/proposed_reel_side.json')['hashes']
    oldp = load(OLD / 'clips_work/proposed_reel_side.json')['hashes']
    checks = dict(current_full_equal_to_ps5i_current=sum(a == b for a, b in zip(cur['full'], old['full'], strict=True)),
                  current_sent_equal_to_ps5i_current=sum(a == b for a, b in zip(cur['sent'], old['sent'], strict=True)),
                  proposed_full_equal_to_ps5i_proposed=sum(a == b for a, b in zip(pro['full'], oldp['full'], strict=True)),
                  frames=len(cur['full']))
    still = OUT / 'look_final' / 'clip_quarter_grab_out_of_tilt.png'
    subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-n', '-i',
                    str(OUT / 'clips' / 'walk_reel_quarter.mp4'), '-vf', f'select=eq(n\\,{FRAME})', '-frames:v', '1',
                    str(still)], check=True)
    record = dict(clips=clips, checks=checks, still=str(still.relative_to(ROOT)), still_frame=FRAME)
    with (OUT / 'clip_receipt.json').open('x') as f:
        json.dump(record, f, indent=2)
        f.write('\n')
    print(json.dumps(record, indent=1))


if __name__ == '__main__':
    main()

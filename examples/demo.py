"""Create a local synthetic 12-second fixture, without any private media."""
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
assets=out/'assets'
assets.mkdir()
subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',
    'testsrc2=size=720x1280:rate=30:duration=12','-f','lavfi','-i',
    'sine=frequency=320:sample_rate=48000:duration=12','-af',
    "volume='if(between(t,3.2,4.6),0,0.25)':eval=frame",
    '-c:v','libx264','-preset','ultrafast','-c:a','aac',str(out/'test.mp4')],check=True)
subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',
    'color=c=0x2C524C:s=720x1280','-vf',
    'drawbox=x=80:y=280:w=560:h=640:c=0xF8EAC3:t=fill,drawgrid=w=180:h=120:t=3:c=0x37584D@0.4',
    '-frames:v','1',str(assets/'报价单.png')],check=True)
subprocess.run([sys.executable,str(root/'scripts/edit.py'),str(out/'test.mp4'),
    '--srt',str(root/'examples/demo.srt'),'--assets',str(assets),'--preview',
    '--out',str(out/'result')]+sys.argv[2:],check=True)

import argparse
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent


def stem(root, target, name, first, second):
    subprocess.run([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", root / "Audio" / first,
        "-i", root / "Audio" / second, "-filter_complex",
        "[0:a][1:a]amix=inputs=2:normalize=0,pan=mono|c0=.5*c0+.5*c1,highpass=f=67,volume=-1.6dB",
        "-ar", "48000", "-c:a", "libopus", "-b:a", "128k", "-application", "audio", "-vbr", "on",
        "-compression_level", "10", "-fflags", "+bitexact", "-flags:a", "+bitexact", target / f"Pursuit{name}.ogg",
    ], check=True)


def main():
    parser = argparse.ArgumentParser(description="Mix the opening film's two soundtracks.")
    parser.add_argument("pursuit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    score = HERE / "resources/pursuit/score.xml"
    if args.output.resolve() != score.parent:
        shutil.copyfile(score, args.output / score.name)
    stem(args.pursuit, args.output, "Music", "01  Score.wav", "02  Drums.wav")
    stem(args.pursuit, args.output, "Fx", "03  Turbines.wav", "04  Air and metal.wav")


if __name__ == "__main__":
    main()

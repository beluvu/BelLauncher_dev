"""Run with the sponge-mixin JAR from the Magma profile as the argument."""
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

source = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as classes:
    subprocess.run(["javac", "-proc:none", "--release", "17", "-classpath", sys.argv[1],
                    "-d", classes, *sorted(source.glob("*.java"))], check=True)
    with ZipFile(source.parent / "magma" / "magma-title.jar", "w") as archive:
        for folder, pattern in [(source, "*.json"), (Path(classes), "**/*.class")]:
            for path in sorted(folder.glob(pattern)):
                archive.writestr(ZipInfo(path.relative_to(folder).as_posix()),
                                 path.read_bytes(), compress_type=ZIP_DEFLATED)

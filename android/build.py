"""Builds the Phone Deck app (PhoneDeck-vN.apk) with the Android command-line tools only: no Gradle, no Android Studio.

python build.py            needs Java 17 and the Android SDK (platform 35, build-tools 35.0.0)
"""
import glob
import os
import secrets
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

VERSION_CODE, VERSION = 16, "3.0"

HERE = Path(__file__).resolve().parent
SDK = Path(os.environ.get("ANDROID_HOME") or os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk"))
BT = SDK / "build-tools" / "35.0.0"
JAR = SDK / "platforms" / "android-35" / "android.jar"
OUT = HERE / "build"
KEYS = HERE / "keystore"


def java_home():
    if os.environ.get("JAVA_HOME") and Path(os.environ["JAVA_HOME"], "bin", "javac.exe").exists():
        return Path(os.environ["JAVA_HOME"])
    for p in [os.path.expandvars(r"%LOCALAPPDATA%\Android\jdk-17")] + sorted(glob.glob(r"C:\Program Files\Microsoft\jdk-17*"), reverse=True):
        if not Path(p, "bin", "javac.exe").exists():
            continue
        return Path(p)
    sys.exit("Java 17 not found: winget install Microsoft.OpenJDK.17")


JDK = java_home()
ENV = {**os.environ, "JAVA_HOME": str(JDK), "PATH": str(JDK / "bin") + os.pathsep + os.environ["PATH"]}


def run(*cmd):
    r = subprocess.run([str(c) for c in cmd], env=ENV, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        sys.exit(f"failed: {Path(str(cmd[0])).name}")
    return r.stdout


def main():
    for f in (BT, JAR):
        if not f.exists():
            sys.exit(f"missing {f}")
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "gen").mkdir(parents=True)

    # 1. resources and manifest
    run(BT / "aapt2.exe", "compile", "--dir", HERE / "res", "-o", OUT / "res.zip")
    run(BT / "aapt2.exe", "link", "-I", JAR, "--manifest", HERE / "AndroidManifest.xml", "-A", HERE / "assets",
        "--min-sdk-version", "29", "--target-sdk-version", "34", "--version-code", VERSION_CODE, "--version-name", VERSION,
        "--java", OUT / "gen", "-o", OUT / "base.apk", OUT / "res.zip")
    bc = OUT / "gen" / "com" / "phonedeck" / "app" / "BuildConfig.java"
    bc.write_text(f'package com.phonedeck.app;\npublic final class BuildConfig {{ public static final String VERSION = "{VERSION}"; }}\n')

    # 2. Java -> classes -> dex
    src = [str(p) for p in (HERE / "src").rglob("*.java")] + [str(p) for p in (OUT / "gen").rglob("*.java")]
    run(JDK / "bin" / "javac.exe", "-Xlint:-options", "-encoding", "UTF-8", "-source", "8", "-target", "8",
        "-bootclasspath", JAR, "-classpath", BT / "core-lambda-stubs.jar", "-d", OUT / "classes", *src)
    (OUT / "dex").mkdir()
    run(BT / "d8.bat", "--release", "--min-api", "29", "--lib", JAR, "--output", OUT / "dex",
        *[str(p) for p in (OUT / "classes").rglob("*.class")])

    # 3. put the code into the package, align, sign
    shutil.copy(OUT / "base.apk", OUT / "unaligned.apk")
    with zipfile.ZipFile(OUT / "unaligned.apk", "a", zipfile.ZIP_DEFLATED) as z:
        z.write(OUT / "dex" / "classes.dex", "classes.dex")
    run(BT / "zipalign.exe", "-p", "-f", "4", OUT / "unaligned.apk", OUT / "aligned.apk")

    KEYS.mkdir(exist_ok=True)
    ks, pw = KEYS / "deck.jks", KEYS / "deck.pass"
    if not ks.exists():  # the app's own signing key: keep it, updates need the same one
        pw.write_text(secrets.token_urlsafe(18))
        run(JDK / "bin" / "keytool.exe", "-genkeypair", "-keystore", ks, "-storepass:file", pw, "-keypass:file", pw,
            "-alias", "deck", "-keyalg", "RSA", "-keysize", "3072", "-validity", "10000", "-dname", "CN=Phone Deck")
    apk = HERE / f"PhoneDeck-v{VERSION}.apk"
    run(BT / "apksigner.bat", "sign", "--ks", ks, "--ks-pass", f"file:{pw}", "--out", apk, OUT / "aligned.apk")
    run(BT / "apksigner.bat", "verify", apk)
    print(f"built {apk.name}  {apk.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

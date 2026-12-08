Import("env")
import os
import shutil
import subprocess
from datetime import datetime

def merge_and_release(source, target, env):
    build_dir = env.subst("$BUILD_DIR")
    progname = env.subst("$PROGNAME")
    project_dir = env.subst("$PROJECT_DIR")

    # File paths in build dir
    bootloader = os.path.join(build_dir, "bootloader.bin")
    partitions = os.path.join(build_dir, "partitions.bin")
    firmware   = os.path.join(build_dir, f"{progname}.bin")
    merged     = os.path.join(build_dir, f"{progname}_merged.bin")

    # Release folder in project root
    release_dir = os.path.join(project_dir, "release_binary")
    os.makedirs(release_dir, exist_ok=True)

    # Remove any previous release binaries so only the latest build lives here
    removed = []
    for fname in os.listdir(release_dir):
        if fname.lower().endswith(".bin"):
            fpath = os.path.join(release_dir, fname)
            try:
                os.remove(fpath)
                removed.append(fname)
            except OSError as e:
                print(f"  Warning: could not remove {fname}: {e}")

    # Date stamp for filenames
    date_str = datetime.now().strftime("%Y-%m-%d_%H%M")

    # Get esptool from PlatformIO packages (avoids broken penv launcher)
    python_exe = env.subst("$PYTHONEXE")
    platform = env.PioPlatform()
    esptool_dir = platform.get_package_dir("tool-esptoolpy")
    esptool_py = os.path.join(esptool_dir, "esptool.py")

    cmd = [
        python_exe, esptool_py,
        "--chip", "esp32c3",
        "merge_bin",
        "-o", merged,
        "--flash_mode", "dio",
        "--flash_freq", "80m",
        "--flash_size", "4MB",
        "0x0",    bootloader,
        "0x8000", partitions,
        "0x10000", firmware,
    ]

    print("\n" + "=" * 70)
    print("Merging firmware image...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("MERGE FAILED:")
        print(result.stderr)
        return

    # Copy files to release_binary with dated names
    merged_out = os.path.join(release_dir, f"firmware_merged_{date_str}.bin")
    normal_out = os.path.join(release_dir, f"firmware_{date_str}.bin")
    shutil.copy2(merged, merged_out)
    shutil.copy2(firmware, normal_out)

    # Console summary
    def size_str(path):
        b = os.path.getsize(path)
        if b < 1024:
            return f"{b} B"
        elif b < 1024 * 1024:
            return f"{b / 1024:.1f} KB"
        else:
            return f"{b / (1024 * 1024):.2f} MB"

    print("-" * 70)
    print("  RELEASE FILES GENERATED")
    print("-" * 70)
    print(f"  MERGED (flash at 0x0):")
    print(f"    {merged_out}")
    print(f"    Size: {size_str(merged_out)}")
    print()
    print(f"  NORMAL (app only, flash at 0x10000):")
    print(f"    {normal_out}")
    print(f"    Size: {size_str(normal_out)}")
    print("-" * 70)

# Run after firmware.bin is produced
env.AddPostAction("$BUILD_DIR/${PROGNAME}.bin", merge_and_release)
set -e
sudo apt-get update -qq
sudo apt-get install -y -qq ffmpeg libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 >/dev/null
if [ ! -x blender/blender ]; then
  curl -fsSL --retry 3 https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz -o b.tar.xz
  mkdir -p blender; tar -xf b.tar.xz -C blender --strip-components=1; rm b.tar.xz
fi

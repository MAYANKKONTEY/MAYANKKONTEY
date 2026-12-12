# Rebuild the artwork (run from the profile repo folder)
pip install fonttools pillow numpy
git clone --depth 1 https://github.com/google/fonts.git ../fonts
git clone --depth 1 https://github.com/MAYANKKONTEY/Konteycodey.git ../shots/Konteycodey
git clone --depth 1 https://github.com/MAYANKKONTEY/ReNWire.git ../shots/ReNWire
python3 tools/gen.py ../fonts assets ../shots

# Terminal animation: animate.py reads the ORIGINAL neofetch.svg and h1.svg
# (take them from git history) and skips files it has already animated.
python3 tools/animate.py <folder-with-originals> assets

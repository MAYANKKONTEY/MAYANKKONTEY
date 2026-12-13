# Rebuild the artwork (run from the profile repo folder)
pip install fonttools pillow numpy
git clone --depth 1 https://github.com/google/fonts.git ../fonts
git clone --depth 1 https://github.com/MAYANKKONTEY/Konteycodey.git ../shots/Konteycodey
git clone --depth 1 https://github.com/MAYANKKONTEY/ReNWire.git ../shots/ReNWire
git clone --depth 1 https://github.com/MAYANKKONTEY/reelverse.git ../shots/reelverse   # private
python3 tools/gen.py ../fonts assets ../shots

# Terminal animation: animate.py reads the ORIGINAL neofetch-v3.svg and h1.svg
# (take them from git history) and skips files it has already animated.
python3 tools/animate.py <folder-with-originals> assets

# Refresh the stats
# 1. Clone your own (non-fork) public repos into ../clones, with full history.
git clone --depth 1 https://github.com/github-linguist/linguist.git ../linguist
TZ=Asia/Kolkata python3 tools/count.py ../clones ../linguist     # needs: pip install pyyaml
# 2. Copy the numbers into tools/stats.json, then rebuild with gen.py.
#    Public repo count, own repo count and live demos are filled in by hand.
#    The "GitHub" line in neofetch-v3.svg is edited by hand too.

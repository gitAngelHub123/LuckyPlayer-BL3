#!/bin/bash
# Copia la versión pública (mods/) a la personal (personal/) y marca la personal.
cd ~/Proyectos/LuckyPlayerBL3
rm -rf personal/LuckyPlayer3 && cp -r mods/LuckyPlayer3 personal/ && rm -rf personal/LuckyPlayer3/__pycache__ personal/LuckyPlayer3/registro.txt
echo "versión personal" > personal/LuckyPlayer3/personal.txt

#!/bin/bash
# ue.sh script.py [opciones]: ejecuta un script de Python en el proyecto sin abrir el editor
cd "$(dirname "$0")/.."; "/c/Program Files/Epic Games/UE_5.6/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$(cygpath -w "$PWD/Guerragame.uproject")" -run=pythonscript -script="$(cygpath -m "$PWD/Herramientas/$1")" -unattended -nosplash -stdout "${@:2}"

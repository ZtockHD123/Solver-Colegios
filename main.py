import sys
import os

# En consolas Windows con codepage no-UTF8 (cp1252, la que trae por defecto
# cmd.exe/PowerShell), imprimir caracteres como "·" o nombres con tildes
# revienta con UnicodeEncodeError a mitad de un experimento — ya nos pasó
# varias veces durante el desarrollo del dominio Horarios Escolares.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from solver.runner import ejecutar_pipeline

def main():
    """Punto de entrada principal para ejecutar el solucionador secuencial."""
    ejecutar_pipeline()

if __name__ == "__main__":
    main()

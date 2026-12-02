import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import subprocess
import sys

# Los tres archivos deben estar en la misma carpeta.
CARPETA = Path(__file__).resolve().parent
ARCHIVO_MEDICAMENTOS = CARPETA / "api-interfaz-medicamentos.py"
ARCHIVO_DOCTORES = CARPETA / "api-interfaz-doctores.py"

# Guarda los procesos para evitar abrir varias copias del mismo sistema.
procesos = {}

def abrir_modulo(nombre, archivo):
    if not archivo.is_file():
        messagebox.showerror(
            "Archivo no encontrado",
            f"No se encontró {archivo.name}.\n\n"
            "Coloca menu_principal.py, api.py y "
            "api-interfaz-doctores.py en la misma carpeta.",
            parent=ventana_principal,
        )
        return

    proceso_actual = procesos.get(nombre)
    if proceso_actual is not None and proceso_actual.poll() is None:
        messagebox.showinfo(
            "Módulo abierto",
            f"La interfaz de {nombre} ya está abierta.",
            parent=ventana_principal,
        )
        return

    try:
        procesos[nombre] = subprocess.Popen(
            [sys.executable, str(archivo)],
            cwd=str(CARPETA),
        )
    except OSError as error:
        messagebox.showerror(
            "No se pudo abrir",
            f"No fue posible iniciar {nombre}:\n{error}",
            parent=ventana_principal,
        )


def cerrar_aplicacion():
    # El menú se cierra sin modificar ni forzar el cierre de las otras interfaces.
    ventana_principal.destroy()

# Menú principal
ventana_principal = tk.Tk()
ventana_principal.title("Interfaz consumir APIRest por AWS/RDS")
ventana_principal.geometry("4000x5000")
ventana_principal.minsize(700, 440)
ventana_principal.configure(bg="#eef3f8")
ventana_principal.protocol("WM_DELETE_WINDOW", cerrar_aplicacion)

encabezado = tk.Frame(ventana_principal, bg="#17365d", height=135)
encabezado.pack(fill="x")
encabezado.pack_propagate(False)

tk.Label(encabezado, text="Interfaz consumir APIRest", font=("Arial", 23, "bold"), fg="white", bg="#17365d").pack(pady=(30, 8))

tk.Label(encabezado, text="¿Qué deseas consultar hoy?", font=("Arial", 12), fg="#dce6f1", bg="#17365d").pack()

contenido = tk.Frame(ventana_principal, bg="#eef3f8")
contenido.pack(fill="both", expand=True, padx=30, pady=30)
contenido.columnconfigure(0, weight=1)
contenido.columnconfigure(1, weight=1)
contenido.rowconfigure(0, weight=1)

# Tarjeta de medicamentos
marco_medicamentos = tk.Frame(contenido, bg="white", bd=1, relief="solid")
marco_medicamentos.grid(row=0, column=0, sticky="nsew", padx=12, pady=5)

tk.Label(marco_medicamentos, text="Medicamentos", font=("Arial", 17, "bold"), fg="#243447", bg="white").pack(pady=(55, 15))

tk.Label(marco_medicamentos, text="Registrar, consultar, editar\ny eliminar medicamentos.", font=("Arial", 11), fg="#5c6773", bg="white", justify="center").pack(pady=10)

tk.Button(marco_medicamentos, text="ABRIR MEDICAMENTOS", command=lambda: abrir_modulo("medicamentos", ARCHIVO_MEDICAMENTOS), font=("Arial", 12, "bold"), bg="#2471a3", fg="white", relief="flat", cursor="hand2", padx=20, pady=13).pack(pady=25)

# Tarjeta de doctores
marco_doctores = tk.Frame(contenido, bg="white", bd=1, relief="solid")
marco_doctores.grid(row=0, column=1, sticky="nsew", padx=12, pady=5)

tk.Label(marco_doctores, text="Doctores", font=("Arial", 17, "bold"), fg="#243447", bg="white").pack(pady=(55, 15))

tk.Label(marco_doctores, text="Registrar, consultar, actualizar\ny eliminar doctores.", font=("Arial", 11), fg="#5c6773", bg="white", justify="center").pack(pady=10)

tk.Button(marco_doctores, text="ABRIR DOCTORES", command=lambda: abrir_modulo("doctores", ARCHIVO_DOCTORES), font=("Arial", 12, "bold"), bg="#218c74", fg="white", relief="flat", cursor="hand2", padx=20, pady=13).pack(pady=25)

pie = tk.Frame(ventana_principal, bg="#eef3f8")
pie.pack(fill="x", padx=30, pady=(0, 18))

tk.Button(pie, text="Salir", command=cerrar_aplicacion, font=("Arial", 10, "bold"), bg="#c0392b", fg="white", relief="flat", cursor="hand2", padx=22, pady=7).pack(side="right")

ventana_principal.mainloop()
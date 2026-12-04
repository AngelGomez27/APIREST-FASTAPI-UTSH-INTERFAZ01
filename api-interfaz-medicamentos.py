import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import requests
import datetime

API = "https://apirest-fastapi-utsh.onrender.com"
RECURSO = "medicamentos"
ID_CAMPO = "id_medicamento"

CAMPOS_RESPALDO = ["nombre", "principio_activo", "concentracion", "forma_farmaceutica",
                "lote", "fecha_caducidad", "precio_unitario", "via_administracion"]

COLUMNAS = [ID_CAMPO] + CAMPOS_RESPALDO
TIPOS = {}     

def llamar(metodo, ruta="", **kwargs):
    try:
        r = requests.request(metodo, f"{API}/{RECURSO}{ruta}", timeout=60, **kwargs)
    except requests.RequestException as e:
        messagebox.showerror("Error de conexión", f"No se pudo conectar con la API:\n{e}", parent=ventana)
        return None
    if r.status_code == 404:
        messagebox.showwarning("No encontrado", "No existe un registro con ese ID.", parent=ventana)
        return None
    if not r.ok:
        messagebox.showerror("Error", f"Código {r.status_code}\n{r.text}", parent=ventana)
        return None
    return r

def configurar_columnas(registro):
    global COLUMNAS
    COLUMNAS = [k for k in registro.keys() if k != ID_CAMPO]
    for k, v in registro.items():
        if v is not None:
            TIPOS[k] = type(v)
    tabla["columns"] = COLUMNAS
    for col in COLUMNAS:
        tabla.heading(col, text=col.replace("_", " ").capitalize())
        tabla.column(col, anchor="center", width=150)

def mostrar_en_tabla(registros):
    tabla.delete(*tabla.get_children())
    for reg in registros:
        tabla.insert("", "end", values=[reg.get(c, "") for c in COLUMNAS])

def convertir(campo, texto):
    texto = texto.strip()
    if texto == "":
        return None
    t = TIPOS.get(campo)
    if t in (int, float):
        try:
            return t(texto)
        except ValueError:
            return texto
    return texto

def pedir_id(titulo):
    valor = simpledialog.askstring(titulo, "Escribe el ID del medicamento:", parent=ventana)
    return valor.strip() if valor and valor.strip() else None

def es_campo_id(campo):
    c = campo.lower()
    return c == "id" or c == ID_CAMPO.lower() or c.startswith("id_") or c.endswith("_id")

def es_campo_oculto(campo):
    if es_campo_id(campo):
        return True
    c = campo.lower().replace("_", "").replace("-", "")
    return any(p in c for p in ("registro", "creacion", "created"))

def formulario(titulo, datos, guardar):
    win = tk.Toplevel(ventana)
    win.title(titulo)
    win.configure(bg="#eef3f8")
    win.wait_visibility()
    win.grab_set()
    origen = list(datos.keys()) if datos else COLUMNAS
    campos = [c for c in origen if not es_campo_oculto(c)]

    entradas = {}
    for i, campo in enumerate(campos):
        tk.Label(win, text=campo.replace("_", " ").capitalize() + ":", font=("Arial", 12), fg="#243447", bg="#eef3f8").grid(row=i, column=0, padx=10, pady=6, sticky="e")
        e = tk.Entry(win, font=("Arial", 12), width=35, bg="white", fg="#243447", insertbackground="#243447")
        e.grid(row=i, column=1, padx=10, pady=6)
        if datos and datos.get(campo) is not None:
            e.insert(0, str(datos[campo]))
        entradas[campo] = e

    def al_guardar():
        payload = {c: convertir(c, e.get()) for c, e in entradas.items()}
        if guardar(payload):
            win.destroy()

    tk.Button(win, text="Guardar", font=("Arial", 12, "bold"), bg="#2471a3", fg="white",
            relief="flat", cursor="hand2", command=al_guardar).grid(
            row=len(campos), column=0, columnspan=2, pady=12)

def listar_todos():
    r = llamar("GET")
    if r:
        datos = r.json()
        if not isinstance(datos, list):
            messagebox.showerror("Error", "La API devolvió un formato inesperado.", parent=ventana)
            return
        if datos:
            configurar_columnas(datos[0])
        mostrar_en_tabla(datos)

def buscar_por_id():
    id_ = pedir_id("Buscar por ID")
    if not id_:
        return
    r = llamar("GET", f"/{id_}")
    if r:
        mostrar_en_tabla([r.json()])

def crear():
    def guardar(payload):
        if llamar("POST", json=payload):
            messagebox.showinfo("Éxito", "Medicamento creado.", parent=ventana)
            listar_todos()
            return True
        return False
    formulario("Nuevo medicamento", None, guardar)

def editar_por_id():
    id_ = pedir_id("Editar por ID")
    if not id_:
        return
    r = llamar("GET", f"/{id_}")

    if not r:
        return

    def guardar(payload):
        if llamar("PUT", f"/{id_}", json=payload):
            messagebox.showinfo("Éxito", "Medicamento actualizado.", parent=ventana)
            listar_todos()
            return True
        return False
    formulario(f"Editar medicamento {id_}", r.json(), guardar)


def eliminar_por_id():
    id_ = pedir_id("Eliminar por ID")
    if not id_:
        return
    if not messagebox.askyesno("Confirmar", f"¿Eliminar el medicamento con ID {id_}?", parent=ventana):
        return
    if llamar("DELETE", f"/{id_}"):
        messagebox.showinfo("Éxito", "Medicamento eliminado.", parent=ventana)
        listar_todos()

ventana = tk.Tk()
ventana.title("API Medicamentos")
try:
    ventana.state("zoomed")
except tk.TclError:
    ventana.attributes("-zoomed", True)
ventana.configure(bg="#eef3f8")

etiqueta1 = tk.Label(ventana, text="Medicamentos", font=("ROG Fonts", 18), fg="black", bg="#eef3f8")
etiqueta1.pack(pady=10, anchor="center")

tiempo = datetime.datetime.now().strftime("%d/%m/%Y")
fecha = tk.Label(ventana, text="Fecha:" + tiempo, font=("ROG Fonts", 14, "bold"), fg="#243447", bg="#eef3f8")
fecha.place(relx=0.75, y=20)

x = 60
for texto, cmd, color, fg in [
    ("Listar todos", listar_todos, "#2471a3", "white"),
    ("Buscar por ID", buscar_por_id, "#2471a3", "white"),
    ("Crear", crear, "#218c74", "white"),
    ("Editar por ID", editar_por_id, "#2471a3", "white"),
    ("Eliminar por ID", eliminar_por_id, "#c0392b", "white"),
]:
    b = tk.Button(ventana, text=texto, command=cmd, bg=color, fg=fg, font=("Arial", 14), relief="flat", cursor="hand2")
    b.place(x=x, y=80)
    ventana.update_idletasks()
    x += b.winfo_reqwidth() + 25

estilo = ttk.Style()
estilo.theme_use("clam")
estilo.configure("Treeview", font=("Arial", 11), rowheight=26, background="white", foreground="#243447", fieldbackground="white")
estilo.configure("Treeview.Heading", font=("Arial", 11, "bold"), background="#17365d", foreground="white")
estilo.map("Treeview", background=[("selected", "#2471a3")], foreground=[("selected", "white")])
estilo.map("Treeview.Heading", background=[("active", "#2471a3")])

tabla = ttk.Treeview(ventana, columns=COLUMNAS, show="headings")
for col in COLUMNAS:
    tabla.heading(col, text=col.replace("_", " ").capitalize())
    tabla.column(col, anchor="center", width=150)
tabla.place(x=60, y=140, relwidth=0.95, relheight=0.68)

btn_salir = tk.Button(ventana, text="Salir del formulario", font=("Arial", 14, "bold"),
                    command=ventana.destroy, bg="#c0392b", fg="white",
                    relief="flat", cursor="hand2")
btn_salir.place(relx=0.5, rely=0.92, anchor="center")


ventana.after(200, listar_todos)
ventana.mainloop()
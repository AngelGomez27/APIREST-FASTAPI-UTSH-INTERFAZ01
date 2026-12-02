import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation
import unicodedata
import requests
import datetime  # Solo este import: así datetime.datetime.now() y datetime.datetime.strptime() funcionan

# Direccion de la API
URL = "https://apirest-fastapi-utsh.onrender.com/doctores"

# Nombres de los campos tal como los recibe tu API de FastAPI
CAMPOS = {"Nombre": "Nombre",
    "Apellidos": "Apellidos",
    "Cédula profesional": "Cedula_Profesional",
    "Especialidad": "Especialidad",
    "Fecha de nacimiento": "Fecha_Nacimiento",
    "Sueldo": "Sueldo",
    "Teléfono": "Telefono",
    "Cargo / puesto": "Cargo_Puesto",
    "Estado": "Estado"}

EJEMPLOS = {"Nombre": "Ejemplo: Juan",
    "Apellidos": "Ejemplo: Pérez López",
    "Cedula_Profesional": "Ejemplo: 12345678",
    "Especialidad": "Ejemplo: Cardiología",
    "Fecha_Nacimiento": "Ejemplo: 1990-05-20",
    "Sueldo": "Ejemplo: 20000.00",
    "Telefono": "Ejemplo: 7711234567",
    "Cargo_Puesto": "Ejemplo: Médico general",
    "Estado": "Ejemplo: Activo"}

# Opciones del buscador
BUSCAR_TODOS = "Todos los campos"
BUSCAR_ID = "ID"
OPCIONES_BUSQUEDA = [BUSCAR_TODOS, BUSCAR_ID] + list(CAMPOS.keys())

entradas = {}
doctores_cargados = []  # Copia local de los doctores que devolvió la API


def convertir_valor(campo, texto):
    texto = texto.strip()

    if texto == "":
        return None

    if campo == "Fecha_Nacimiento":
        try:
            datetime.datetime.strptime(texto, "%Y-%m-%d")
        except ValueError:
            raise ValueError("La fecha debe tener el formato AAAA-MM-DD. Ejemplo: 1990-05-20.")
        return texto

    if campo == "Sueldo":
        try:
            sueldo = Decimal(texto)
        except InvalidOperation:
            raise ValueError("El sueldo debe ser un número. Ejemplo: 20000.00.")

        if not sueldo.is_finite() or sueldo < 0:
            raise ValueError("El sueldo debe ser un número válido y no negativo.")

        if sueldo.as_tuple().exponent < -2:
            raise ValueError("El sueldo puede tener máximo dos decimales.")

        if sueldo >= Decimal("100000000"):
            raise ValueError("El sueldo no puede tener más de 8 dígitos enteros.")

        # Se envía como texto; FastAPI lo convierte a Decimal.
        return format(sueldo, ".2f")

    if campo == "Cedula_Profesional" and len(texto) > 8:
        raise ValueError("La cédula profesional debe tener máximo 8 caracteres.")

    if campo == "Telefono" and len(texto) > 10:
        raise ValueError("El teléfono debe tener máximo 10 caracteres.")

    return texto


def obtener_mensaje_error(respuesta):
    try:
        contenido = respuesta.json()
        # En errores 422 FastAPI manda "detail" como lista, por eso se convierte a texto
        return str(contenido.get("detail", respuesta.text))
    except ValueError:
        return respuesta.text


# ---------------------------------------------------------------- Tabla y búsqueda

def normalizar(texto):
    """Minúsculas y sin acentos, para que 'cardiologia' encuentre 'Cardiología'."""
    texto = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def mostrar_en_tabla(doctores):
    for fila in tabla.get_children():
        tabla.delete(fila)

    for doctor in doctores:
        valores = [doctor.get("Id_Doctor", "")]

        for campo_api in CAMPOS.values():
            valores.append(doctor.get(campo_api) or "")

        tabla.insert("", tk.END, values=valores)

    etiqueta_resultados.config(text=f"Mostrando {len(doctores)} de {len(doctores_cargados)} doctores")


def buscar_doctores(evento=None):
    texto = normalizar(entrada_busqueda.get().strip())
    campo_elegido = lista_busqueda.get()

    # Sin texto de búsqueda se muestran todos los doctores
    if texto == "":
        mostrar_en_tabla(doctores_cargados)
        return

    resultados = []

    for doctor in doctores_cargados:
        if campo_elegido == BUSCAR_ID:
            # El ID se compara completo para que "1" no traiga también al 10, 11, etc.
            coincide = texto == normalizar(doctor.get("Id_Doctor", ""))
        else:
            if campo_elegido == BUSCAR_TODOS:
                candidatos = [doctor.get("Id_Doctor")]
                candidatos += [doctor.get(campo_api) for campo_api in CAMPOS.values()]
            else:
                candidatos = [doctor.get(CAMPOS[campo_elegido])]

            coincide = any(texto in normalizar(valor) for valor in candidatos if valor is not None)

        if coincide:
            resultados.append(doctor)

    mostrar_en_tabla(resultados)


def limpiar_busqueda():
    entrada_busqueda.delete(0, tk.END)
    lista_busqueda.set(BUSCAR_TODOS)
    mostrar_en_tabla(doctores_cargados)


def cargar_doctores():
    global doctores_cargados

    try:
        respuesta = requests.get(URL, timeout=60)
        respuesta.raise_for_status()
        doctores_cargados = respuesta.json()

        # Se vuelve a aplicar la búsqueda activa (si no hay texto, muestra todos)
        buscar_doctores()

    except requests.exceptions.RequestException as error:
        messagebox.showerror("Error de conexión", f"No se pudo consultar la API:\n{error}")
    except (ValueError, TypeError) as error:
        messagebox.showerror("Error", f"No se pudieron leer los doctores:\n{error}")


# ---------------------------------------------------------------- Registrar / actualizar / eliminar

def registrar_doctor():
    datos = {}

    try:
        for campo_api, entrada in entradas.items():
            datos[campo_api] = convertir_valor(campo_api, entrada.get())

        respuesta = requests.post(URL, json=datos, timeout=30)

        if respuesta.status_code == 201:
            messagebox.showinfo("Correcto", "Doctor registrado correctamente.")
            for entrada in entradas.values():
                entrada.delete(0, tk.END)
            cargar_doctores()
        else:
            messagebox.showerror("Error al registrar", obtener_mensaje_error(respuesta))

    except ValueError as error:
        messagebox.showwarning("Revisa los datos", str(error))
    except requests.exceptions.RequestException as error:
        messagebox.showerror("Error de conexión", str(error))


def seleccionar_doctor(evento):
    seleccion = tabla.selection()

    if seleccion:
        datos = tabla.item(seleccion[0], "values")
        entrada_id.delete(0, tk.END)
        entrada_id.insert(0, datos[0])


def mostrar_ejemplo(evento=None):
    campo_elegido = lista_campos.get()
    campo_api = CAMPOS.get(campo_elegido)

    if campo_api:
        etiqueta_ejemplo.config(text=EJEMPLOS[campo_api])


def actualizar_doctor():
    id_doctor = entrada_id.get().strip()
    campo_elegido = lista_campos.get()
    nuevo_texto = entrada_nuevo.get()

    if not id_doctor.isdigit():
        messagebox.showwarning("Aviso", "Selecciona un doctor de la tabla o escribe un ID válido.")
        return

    if campo_elegido not in CAMPOS:
        messagebox.showwarning("Aviso", "Selecciona el campo que deseas modificar.")
        return

    campo_api = CAMPOS[campo_elegido]

    try:
        respuesta_get = requests.get(f"{URL}/{id_doctor}", timeout=30)

        if respuesta_get.status_code != 200:
            messagebox.showerror("Error", obtener_mensaje_error(respuesta_get))
            return

        doctor = respuesta_get.json()

        datos = {}
        for nombre_api in CAMPOS.values():
            datos[nombre_api] = doctor.get(nombre_api)

        datos[campo_api] = convertir_valor(campo_api, nuevo_texto)

        respuesta_put = requests.put(f"{URL}/{id_doctor}", json=datos, timeout=30)

        if respuesta_put.status_code == 200:
            messagebox.showinfo("Correcto", f"Se actualizó: {campo_elegido}.")
            entrada_nuevo.delete(0, tk.END)
            cargar_doctores()
        else:
            messagebox.showerror("Error al actualizar", obtener_mensaje_error(respuesta_put))

    except ValueError as error:
        messagebox.showwarning("Revisa el dato", str(error))
    except requests.exceptions.RequestException as error:
        messagebox.showerror("Error de conexión", str(error))


def eliminar_doctor():
    id_doctor = entrada_id.get().strip()

    if not id_doctor.isdigit():
        messagebox.showwarning("Aviso", "Selecciona un doctor de la tabla o escribe un ID válido.")
        return

    confirmar = messagebox.askyesno("Confirmar eliminación", f"¿Seguro que deseas eliminar al doctor con ID {id_doctor}?")

    if confirmar:
        try:
            respuesta = requests.delete(f"{URL}/{id_doctor}", timeout=30)

            if respuesta.status_code == 200:
                messagebox.showinfo("Correcto", "Doctor eliminado correctamente.")
                entrada_id.delete(0, tk.END)
                cargar_doctores()
            else:
                messagebox.showerror("Error al eliminar", obtener_mensaje_error(respuesta))

        except requests.exceptions.RequestException as error:
            messagebox.showerror("Error de conexión", str(error))


# ---------------------------------------------------------------- Interfaz

ventana = tk.Tk()
ventana.title("API Doctores")
ventana.geometry("1400x800")
try:
    ventana.state("zoomed")  # Maximizada en Windows
except tk.TclError:
    pass
ventana.configure(bg="#eef3f8")

tiempo = datetime.datetime.now().strftime("%d/%m/%Y")
fecha = tk.Label(ventana, text="Fecha:" + tiempo, font=("ROG Fonts", 14, "bold"), fg="#243447", bg="#eef3f8")
fecha.place(relx=0.75, y=20)

etiqueta_titulo = tk.Label(ventana, text="Gestión de Doctores", font=("Arial", 16), fg="black", bg="#eef3f8")
etiqueta_titulo.pack(pady=10)

marco_registro = tk.LabelFrame(ventana, text="Registrar doctor", bg="white", fg="#17365d")
marco_registro.pack(fill="x", padx=10, pady=5)

for i, (etiqueta, campo_api) in enumerate(CAMPOS.items()):
    fila = i // 3
    columna = (i % 3) * 3

    tk.Label(marco_registro, text=etiqueta, bg="white", fg="#243447").grid(row=fila * 2, column=columna, padx=5, pady=3, sticky="w")

    entrada = tk.Entry(marco_registro, width=22, bg="white", fg="#243447")
    entrada.grid(row=fila * 2, column=columna + 1, padx=5, pady=3, sticky="w")
    entradas[campo_api] = entrada

    tk.Label(marco_registro, text=EJEMPLOS[campo_api], fg="#5c6773", bg="white").grid(row=fila * 2 + 1, column=columna + 1, padx=5, sticky="w")

boton_registrar = tk.Button(marco_registro, text="Registrar doctor", command=registrar_doctor, bg="#218c74", fg="white")
boton_registrar.grid(row=6, column=0, columnspan=3, pady=8)

# Actualizar/Eliminar
marco_editar = tk.LabelFrame(ventana, text="Actualizar o eliminar doctor", bg="white", fg="#17365d")
marco_editar.pack(fill="x", padx=10, pady=5)

tk.Label(marco_editar, text="ID del doctor", bg="white", fg="#243447").grid(row=0, column=0, padx=5, pady=5)
entrada_id = tk.Entry(marco_editar, width=10, bg="white", fg="#243447")
entrada_id.grid(row=0, column=1, padx=5, pady=5)

tk.Label(marco_editar, text="Campo a modificar", bg="white", fg="#243447").grid(row=0, column=2, padx=5, pady=5)
estilo = ttk.Style()
estilo.configure("TCombobox", fieldbackground="white", background="#dce6f1", foreground="#243447")
lista_campos = ttk.Combobox(marco_editar, values=list(CAMPOS.keys()), state="readonly", width=22)
lista_campos.grid(row=0, column=3, padx=5, pady=5)
lista_campos.set("Especialidad")
lista_campos.bind("<<ComboboxSelected>>", mostrar_ejemplo)

tk.Label(marco_editar, text="Nuevo valor", bg="white", fg="#243447").grid(row=0, column=4, padx=5, pady=5)
entrada_nuevo = tk.Entry(marco_editar, width=25, bg="white", fg="#243447")
entrada_nuevo.grid(row=0, column=5, padx=5, pady=5)

etiqueta_ejemplo = tk.Label(marco_editar, text=EJEMPLOS["Especialidad"], fg="#5c6773", bg="white")
etiqueta_ejemplo.grid(row=1, column=5, padx=5, sticky="w")

boton_actualizar = tk.Button(marco_editar, text="Actualizar", command=actualizar_doctor, bg="#2471a3", fg="white")
boton_actualizar.grid(row=2, column=1, pady=8)

boton_eliminar = tk.Button(marco_editar, text="Eliminar", command=eliminar_doctor, bg="#c0392b", fg="white")
boton_eliminar.grid(row=2, column=3, pady=8)

# Buscar
marco_busqueda = tk.LabelFrame(ventana, text="Buscar doctor", bg="white", fg="#17365d")
marco_busqueda.pack(fill="x", padx=10, pady=5)

tk.Label(marco_busqueda, text="Buscar en", bg="white", fg="#243447").grid(row=0, column=0, padx=5, pady=5)
lista_busqueda = ttk.Combobox(marco_busqueda, values=OPCIONES_BUSQUEDA, state="readonly", width=22)
lista_busqueda.grid(row=0, column=1, padx=5, pady=5)
lista_busqueda.set(BUSCAR_TODOS)
lista_busqueda.bind("<<ComboboxSelected>>", buscar_doctores)

tk.Label(marco_busqueda, text="Texto a buscar", bg="white", fg="#243447").grid(row=0, column=2, padx=5, pady=5)
entrada_busqueda = tk.Entry(marco_busqueda, width=30, bg="white", fg="#243447")
entrada_busqueda.grid(row=0, column=3, padx=5, pady=5)
entrada_busqueda.bind("<KeyRelease>", buscar_doctores)  # Filtra mientras escribes
entrada_busqueda.bind("<Return>", buscar_doctores)

boton_buscar = tk.Button(marco_busqueda, text="Buscar", command=buscar_doctores, bg="#2471a3", fg="white")
boton_buscar.grid(row=0, column=4, padx=5, pady=5)

boton_limpiar = tk.Button(marco_busqueda, text="Limpiar", command=limpiar_busqueda, bg="#7f8c8d", fg="white")
boton_limpiar.grid(row=0, column=5, padx=5, pady=5)

etiqueta_resultados = tk.Label(marco_busqueda, text="", fg="#5c6773", bg="white")
etiqueta_resultados.grid(row=0, column=6, padx=10, pady=5, sticky="w")

# Botón de recargar: se empaca ANTES que la tabla y pegado abajo, así siempre queda visible
boton_cargar = tk.Button(ventana, text="Actualizar lista", command=cargar_doctores, bg="#2471a3", fg="white")
boton_cargar.pack(side="bottom", pady=8)

# mostrar doctores
marco_tabla = tk.LabelFrame(ventana, text="Lista de doctores", bg="white", fg="#17365d")
marco_tabla.pack(fill="both", expand=True, padx=10, pady=5)

columnas = ("Id_Doctor", "Nombre", "Apellidos", "Cedula_Profesional", "Especialidad", "Fecha_Nacimiento", "Sueldo", "Telefono", "Cargo_Puesto", "Estado")

estilo.configure("Treeview", background="white", foreground="#243447", fieldbackground="black")
estilo.configure("Treeview.Heading", background="#17365d", foreground="black")
tabla = ttk.Treeview(marco_tabla, columns=columnas, show="headings", height=10)

for columna in columnas:
    tabla.heading(columna, text=columna)
    tabla.column(columna, width=115, anchor="center")

barra_horizontal = ttk.Scrollbar(marco_tabla, orient="horizontal", command=tabla.xview)
tabla.configure(xscrollcommand=barra_horizontal.set)
tabla.pack(fill="both", expand=True)
barra_horizontal.pack(fill="x")
tabla.bind("<<TreeviewSelect>>", seleccionar_doctor)

# Cargar doctores al iniciar el programa
cargar_doctores()

ventana.mainloop()
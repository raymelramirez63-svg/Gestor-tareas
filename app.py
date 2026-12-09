"""Interfaz gráfica del gestor de tareas, usando Tkinter y SQLite."""
import calendar
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
from almacen import GestorTareas, ESTADOS, PRIORIDADES


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gestor de tareas")
        self.geometry("1050x620")
        self.minsize(850, 500)
        self.gestor = GestorTareas(str(Path(__file__).with_name("tareas.db")))
        self.seleccion = None
        self.encargado = tk.StringVar()
        self.protocol("WM_DELETE_WINDOW", self.salir)
        self.construir()
        self.actualizar()

    def construir(self):
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text="Gestor de tareas", font=("Arial", 20, "bold")).pack(anchor="w")
        ttk.Label(marco, text="Organiza tus pendientes y sigue su progreso.").pack(anchor="w", pady=(0, 12))
        cuerpo = ttk.Frame(marco)
        cuerpo.pack(fill="both", expand=True)
        formulario = ttk.LabelFrame(cuerpo, text="Datos de la tarea", padding=12)
        formulario.pack(side="left", fill="y", padx=(0, 12))
        self.campos = {}
        for clave, etiqueta in (("titulo", "Título *"), ("descripcion", "Descripción"), ("prioridad", "Prioridad"), ("fecha", "Fecha límite * (AAAA-MM-DD)"), ("estado", "Estado")):
            ttk.Label(formulario, text=etiqueta).pack(anchor="w", pady=(8, 2))
            if clave in ("prioridad", "estado"):
                valores = PRIORIDADES if clave == "prioridad" else ESTADOS
                control = ttk.Combobox(formulario, values=valores, state="readonly", width=29)
                control.set("Media" if clave == "prioridad" else "Pendiente")
            elif clave == "fecha":
                fila = ttk.Frame(formulario)
                fila.pack(fill="x")
                ttk.Button(fila, text="Calendario ▾", command=self.elegir_fecha).pack(side="right")
                control = ttk.Entry(fila, width=13)
            else:
                control = ttk.Entry(formulario, width=32)
            control.pack(fill="x")
            self.campos[clave] = control
        fila_encargado = ttk.Frame(formulario)
        fila_encargado.pack(fill="x", pady=(8, 0))
        ttk.Button(fila_encargado, text="Asignar encargado", command=self.asignar_encargado).pack(side="left")
        ttk.Entry(fila_encargado, textvariable=self.encargado, state="readonly", width=15).pack(side="left", fill="x", expand=True)
        ttk.Button(formulario, text="Guardar tarea", command=self.guardar).pack(fill="x", pady=(18, 4))
        ttk.Button(formulario, text="Nueva / limpiar", command=self.limpiar).pack(fill="x", pady=4)
        ttk.Button(formulario, text="Eliminar seleccionada", command=self.eliminar).pack(fill="x", pady=4)
        ttk.Button(formulario, text="Ver descripción", command=self.ver_detalle).pack(fill="x", pady=4)
        lista = ttk.Frame(cuerpo)
        lista.pack(side="left", fill="both", expand=True)
        barra = ttk.Frame(lista)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Buscar:").pack(side="left")
        self.busqueda = tk.StringVar()
        self.busqueda.trace_add("write", lambda *_: self.actualizar())
        ttk.Entry(barra, textvariable=self.busqueda).pack(side="left", fill="x", expand=True, padx=8)
        self.solo_vencidas = tk.BooleanVar()
        ttk.Checkbutton(barra, text="Solo vencidas", variable=self.solo_vencidas, command=self.actualizar).pack(side="right")
        columnas = ("id", "titulo", "prioridad", "fecha", "estado", "encargado")
        self.tabla = ttk.Treeview(lista, columns=columnas, show="headings", selectmode="browse")
        for clave, titulo, ancho in (("id", "ID", 45), ("titulo", "Título", 220), ("prioridad", "Prioridad", 85), ("fecha", "Fecha límite", 100), ("estado", "Estado", 105), ("encargado", "Encargado", 110)):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, minwidth=45, stretch=clave == "titulo")
        scroll = ttk.Scrollbar(lista, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar)
        self.tabla.bind("<Double-1>", self.abrir_fila)
        ttk.Label(marco, text="Selecciona una tarea para editar sus datos o cambiar su estado.").pack(anchor="w", pady=(10, 0))

    def elegir_fecha(self):
        campo = self.campos["fecha"]
        try:
            inicial = date.fromisoformat(campo.get().strip())
        except ValueError:
            inicial = date.today()
        meses = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
                 "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
        ventana = tk.Toplevel(self)
        ventana.title("Elegir fecha límite")
        ventana.transient(self)
        ventana.resizable(False, False)
        marco = ttk.Frame(ventana, padding=8)
        marco.pack()
        mes = ttk.Combobox(marco, values=meses, width=11, state="readonly")
        mes.current(inicial.month - 1)
        mes.grid(row=0, column=1, columnspan=3)
        anio = tk.StringVar(value=str(inicial.year))
        ttk.Spinbox(marco, from_=1, to=9999, width=5, textvariable=anio).grid(row=0, column=4, columnspan=2)
        dias = ttk.Frame(marco)
        dias.grid(row=2, column=0, columnspan=7)

        def escoger(fecha):
            campo.delete(0, "end")
            campo.insert(0, fecha.isoformat())
            ventana.destroy()
            campo.focus_set()

        def dibujar(*_):
            for boton in dias.winfo_children():
                boton.destroy()
            valor = anio.get()
            if not valor.isascii() or not valor.isdigit() or len(valor) > 4 or int(valor) == 0:
                ttk.Label(dias, text="Escribe un año entre 1 y 9999.").grid()
                return
            numero_mes = mes.current() + 1
            for fila, semana in enumerate(calendar.monthcalendar(int(valor), numero_mes)):
                for columna, dia in enumerate(semana):
                    if dia:
                        fecha = date(int(valor), numero_mes, dia)
                        boton = ttk.Button(dias, text=str(dia), width=3,
                                           command=lambda f=fecha: escoger(f))
                        boton.grid(row=fila, column=columna)
                        if fecha == inicial:
                            boton.configure(default="active")

        def mover(paso):
            valor = anio.get()
            if not valor.isascii() or not valor.isdigit() or len(valor) > 4:
                return
            nuevo_anio, indice_mes = divmod(int(valor) * 12 + mes.current() + paso, 12)
            if 1 <= nuevo_anio <= 9999:
                mes.current(indice_mes)
                anio.set(str(nuevo_anio))

        ttk.Button(marco, text="‹", width=2, command=lambda: mover(-1)).grid(row=0, column=0)
        ttk.Button(marco, text="›", width=2, command=lambda: mover(1)).grid(row=0, column=6)
        for columna, nombre in enumerate(("Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do")):
            marco.columnconfigure(columna, weight=1, uniform="semana")
            ttk.Label(marco, text=nombre).grid(row=1, column=columna, pady=4)
        mes.bind("<<ComboboxSelected>>", dibujar)
        anio.trace_add("write", dibujar)
        ventana.bind("<Escape>", lambda _: ventana.destroy())
        dibujar()
        ventana.update_idletasks()
        x = campo.winfo_rootx()
        y = campo.winfo_rooty() + campo.winfo_height()
        if y + ventana.winfo_reqheight() > ventana.winfo_screenheight() - 45:
            y = campo.winfo_rooty() - ventana.winfo_reqheight() - 30
        ventana.geometry(f"+{max(0, x)}+{max(0, y)}")
        ventana.grab_set()
        mes.focus_set()

    def actualizar(self):
        self.registros = {fila[0]: fila for fila in self.gestor.listar(self.busqueda.get(), self.solo_vencidas.get())}
        self.tabla.delete(*self.tabla.get_children())
        for id_, titulo, descripcion, prioridad, fecha, estado, encargado in self.registros.values():
            self.tabla.insert("", "end", iid=str(id_), values=(id_, titulo, prioridad, fecha, estado, encargado or "Sin asignar"))

    def abrir_fila(self, evento):
        fila = self.tabla.identify_row(evento.y)
        if fila:
            self.tabla.selection_set(fila)
            self.ver_detalle()

    def ver_detalle(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Detalle de tarea", "Selecciona una tarea en la lista.", parent=self)
            return
        numero, titulo, descripcion, prioridad, fecha, estado, encargado = self.registros[int(seleccion[0])]
        ventana = tk.Toplevel(self)
        ventana.title(f"Detalle de la tarea {numero}")
        ventana.transient(self)
        ventana.geometry("560x380")
        marco = ttk.Frame(ventana, padding=16)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text=titulo, font=("Arial", 15, "bold"), wraplength=485).pack(anchor="w")
        ttk.Label(marco, text=f"{estado}   ·   Prioridad {prioridad}   ·   Fecha límite {fecha or 'sin registrar'}").pack(anchor="w", pady=8)
        ttk.Label(marco, text=f"Encargado: {encargado or 'Sin asignar'}", wraplength=485).pack(anchor="w")
        ttk.Label(marco, text="Descripción").pack(anchor="w")
        ttk.Button(marco, text="Cerrar", command=ventana.destroy).pack(side="bottom", anchor="e", pady=(8, 0))
        texto = ScrolledText(marco, wrap="word", height=6, font="TkDefaultFont")
        texto.pack(fill="both", expand=True)
        texto.insert("1.0", descripcion or "Esta tarea aún no tiene descripción.")
        texto.configure(state="disabled")
        ventana.bind("<Escape>", lambda _evento: ventana.destroy())

    def cargar(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        fila = self.registros.get(int(seleccion[0]))
        if not fila:
            return
        self.encargado.set(fila[6])
        self.seleccion = fila[0]
        for clave, valor in zip(("titulo", "descripcion", "prioridad", "fecha", "estado"), fila[1:]):
            campo = self.campos[clave]
            if isinstance(campo, ttk.Combobox):
                campo.set(valor)
            else:
                campo.delete(0, "end")
                campo.insert(0, valor)

    def asignar_encargado(self):
        nombre = simpledialog.askstring("Asignar encargado", "Nombre del encargado (déjalo vacío para quitarlo):",
                                        initialvalue=self.encargado.get(), parent=self)
        if nombre is not None:
            self.encargado.set(nombre.strip())

    def limpiar(self):
        self.encargado.set("")
        self.seleccion = None
        for clave, campo in self.campos.items():
            if isinstance(campo, ttk.Combobox):
                campo.set("Media" if clave == "prioridad" else "Pendiente")
            else:
                campo.delete(0, "end")
        self.tabla.selection_remove(self.tabla.selection())

    def guardar(self):
        try:
            tarea_id = self.gestor.guardar(*(self.campos[k].get() for k in ("titulo", "descripcion", "prioridad", "fecha", "estado")), tarea_id=self.seleccion, encargado=self.encargado.get())
        except ValueError as error:
            messagebox.showerror("Datos incorrectos", str(error))
            return
        self.limpiar()
        self.actualizar()
        if tarea_id not in self.registros:
            messagebox.showinfo("Tarea guardada", "La tarea se guardó. Los filtros actuales la ocultan.", parent=self)

    def eliminar(self):
        if self.seleccion is None:
            messagebox.showinfo("Selecciona una tarea", "Selecciona la tarea que deseas eliminar.")
            return
        if messagebox.askyesno("Confirmar eliminación", "¿Deseas eliminar esta tarea?"):
            self.gestor.eliminar(self.seleccion)
            self.limpiar()
            self.actualizar()

    def salir(self):
        self.gestor.cerrar()
        self.destroy()


if __name__ == "__main__":
    Aplicacion().mainloop()

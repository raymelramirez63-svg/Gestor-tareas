"""Controles para filtrar tareas, consultar el calendario y eliminar proyectos."""
import calendar
from collections import defaultdict
from datetime import date, timedelta
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from almacen import ESTADOS, ORDENES, PRIORIDADES

MESES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")


class FiltrosTareas(ttk.Frame):
    FECHAS = ("Todas las fechas", "Sin vencidas", "Solo vencidas", "Vencen hoy", "Próximos 7 días")

    def __init__(self, padre, actualizar):
        super().__init__(padre)
        principal = ttk.Frame(self)
        principal.pack(fill="x")
        secundario = ttk.Frame(self)
        secundario.pack(fill="x", pady=(4, 0))
        self.orden = self.selector(principal, "Orden", tuple(ORDENES), 23, actualizar)
        self.estado = self.selector(principal, "Estado", ("Todos", *ESTADOS), 12, actualizar)
        self.prioridad = self.selector(principal, "Prioridad", ("Todas", *PRIORIDADES), 7, actualizar)
        self.fechas = self.selector(secundario, "Fecha", self.FECHAS, 17, actualizar)
        self.ocultar_completadas = tk.BooleanVar(master=self)
        ttk.Checkbutton(secundario, text="Ocultar completadas", variable=self.ocultar_completadas,
                        command=actualizar).pack(side="left", padx=(8, 0))

    @staticmethod
    def selector(fila, texto, opciones, ancho, actualizar):
        ttk.Label(fila, text=texto).pack(side="left", padx=(0, 4))
        selector = ttk.Combobox(fila, values=opciones, state="readonly", width=ancho)
        selector.pack(side="left", padx=(0, 8))
        selector.current(0)
        selector.bind("<<ComboboxSelected>>", lambda _evento: actualizar())
        return selector

    def opciones(self):
        fechas = self.fechas.get()
        hoy = date.today()
        desde = hasta = None
        if fechas == "Vencen hoy":
            desde = hasta = hoy.isoformat()
        elif fechas == "Próximos 7 días":
            desde, hasta = hoy.isoformat(), (hoy + timedelta(days=6)).isoformat()
        return {
            "orden": self.orden.get(),
            "estado": self.estado.get() if self.estado.current() else None,
            "prioridad": self.prioridad.get() if self.prioridad.current() else None,
            "solo_vencidas": fechas == "Solo vencidas",
            "ocultar_vencidas": fechas == "Sin vencidas",
            "ocultar_completadas": self.ocultar_completadas.get(),
            "desde": desde,
            "hasta": hasta,
        }

    def limpiar(self):
        for selector in (self.estado, self.prioridad, self.fechas):
            selector.current(0)
        self.ocultar_completadas.set(False)


class CalendarioTareas(ttk.Frame):
    def __init__(self, padre, gestor, mostrar_detalle):
        super().__init__(padre, padding=12)
        self.gestor = gestor
        self.mostrar_detalle = mostrar_detalle
        self.mes = date.today().replace(day=1)
        self.ids_proyectos = [None]
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Button(barra, text="‹ Mes anterior", command=lambda: self.mover(-1)).pack(side="left")
        ttk.Button(barra, text="Hoy", command=self.ir_a_hoy).pack(side="left", padx=6)
        ttk.Button(barra, text="Mes siguiente ›", command=lambda: self.mover(1)).pack(side="left")
        self.titulo = ttk.Label(barra, font=("Arial", 14, "bold"))
        self.titulo.pack(side="left", padx=16)
        self.selector = ttk.Combobox(barra, values=("Todos los proyectos",), state="readonly", width=23)
        self.selector.current(0)
        self.selector.pack(side="right")
        self.selector.bind("<<ComboboxSelected>>", lambda _: self.actualizar())
        self.cuadricula = ttk.Frame(self)
        self.cuadricula.pack(fill="both", expand=True)
        for columna in range(7):
            self.cuadricula.columnconfigure(columna, weight=1, uniform="dias")

    def actualizar_proyectos(self, proyectos):
        actual = self.ids_proyectos[max(0, self.selector.current())]
        self.ids_proyectos = [None, *proyectos]
        etiqueta = "Todos los proyectos"
        while etiqueta in proyectos.values():
            etiqueta = f"({etiqueta})"
        self.selector.configure(values=(etiqueta, *proyectos.values()))
        self.selector.current(self.ids_proyectos.index(actual) if actual in self.ids_proyectos else 0)
        self.actualizar()

    def mover(self, paso):
        anio, mes = divmod(self.mes.year * 12 + self.mes.month - 1 + paso, 12)
        if 1 <= anio <= 9999:
            self.mes = date(anio, mes + 1, 1)
            self.actualizar()

    def ir_a_hoy(self):
        self.mes = date.today().replace(day=1)
        self.actualizar()

    def actualizar(self):
        for control in self.cuadricula.winfo_children():
            control.destroy()
        anio, mes = self.mes.year, self.mes.month
        self.titulo.configure(text=f"{MESES[mes-1]} {anio}")
        semanas = calendar.monthcalendar(anio, mes)
        ultimo_dia = self.mes.replace(day=calendar.monthrange(anio, mes)[1])
        self.por_fecha = defaultdict(list)
        proyecto_id = self.ids_proyectos[max(0, self.selector.current())]
        for tarea in self.gestor.listar(incluir_proyecto=True, desde=self.mes.isoformat(),
                                        hasta=ultimo_dia.isoformat(), proyecto_id=proyecto_id,
                                        orden="Título A–Z"):
            self.por_fecha[tarea[4]].append(tarea)
        for columna, nombre in enumerate(("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")):
            ttk.Label(self.cuadricula, text=nombre).grid(row=0, column=columna, pady=(0, 4))
        for fila in range(1, 7):
            self.cuadricula.rowconfigure(fila, weight=1 if fila <= len(semanas) else 0, uniform="semanas")
        hoy = date.today()
        for fila, semana in enumerate(semanas, 1):
            for columna, numero in enumerate(semana):
                celda = ttk.Frame(self.cuadricula, relief="solid", borderwidth=1, padding=3)
                celda.grid(row=fila, column=columna, sticky="nsew", padx=1, pady=1)
                celda.pack_propagate(False)
                celda.configure(width=1, height=1)
                if numero:
                    fecha = self.mes.replace(day=numero)
                    tareas = self.por_fecha.get(fecha.isoformat(), [])
                    cabecera = ttk.Frame(celda)
                    cabecera.pack(fill="x")
                    boton = ttk.Button(cabecera, text=f"{numero} · Hoy" if fecha == hoy else str(numero),
                                       width=7, command=lambda dia=fecha: self.ver_dia(dia))
                    boton.pack(side="left")
                    if len(tareas) > 2:
                        ttk.Label(cabecera, text=f"+{len(tareas)-2}").pack(side="right")
                    for tarea in tareas[:2]:
                        titulo = tarea[1]
                        breve = titulo[:18] + "…" if len(titulo) > 18 else titulo
                        marcador = "✓" if tarea[5] == "Completada" else "•"
                        ttk.Label(celda, text=f"{marcador} {breve}", width=21).pack(anchor="w")

    def ver_dia(self, fecha):
        ventana = tk.Toplevel(self)
        ventana.title(f"Tareas del {fecha.strftime('%d/%m/%Y')}")
        ventana.transient(self.winfo_toplevel())
        ventana.geometry("560x300")
        marco = ttk.Frame(ventana, padding=12)
        marco.pack(fill="both", expand=True)
        tareas = {str(tarea[0]): tarea for tarea in self.por_fecha.get(fecha.isoformat(), [])}
        if not tareas:
            ttk.Label(marco, text="No hay tareas con vencimiento en esta fecha.").pack(anchor="w")
            return
        lista = ttk.Treeview(marco, columns=("titulo", "estado"), show="headings", selectmode="browse")
        lista.heading("titulo", text="Tarea")
        lista.heading("estado", text="Estado")
        lista.column("titulo", width=330)
        lista.column("estado", width=130)
        barra = ttk.Scrollbar(marco, orient="vertical", command=lista.yview)
        lista.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        lista.pack(fill="both", expand=True)
        for identificador, tarea in tareas.items():
            lista.insert("", "end", iid=identificador, values=(tarea[1], tarea[5]))
        lista.bind("<Double-1>", lambda evento: abrir(lista.identify_row(evento.y)))
        lista.bind("<Return>", lambda _: abrir(lista.focus()))

        def abrir(identificador):
            if identificador:
                self.mostrar_detalle(tareas[identificador])


class EliminarProyecto(simpledialog.Dialog):
    def __init__(self, padre, nombre, cantidad, destinos):
        self.nombre = nombre
        self.cantidad = cantidad
        self.destinos = destinos
        self.result = None
        super().__init__(padre, title="Eliminar proyecto")

    def body(self, marco):
        ttk.Label(marco, text=f"«{self.nombre}» contiene {self.cantidad} tareas.",
                  wraplength=365).pack(anchor="w", pady=(0, 10))
        self.modo = tk.StringVar(master=self, value="conservar")
        conservar = ttk.Radiobutton(marco, text="Dejar las tareas sin proyecto",
                                    variable=self.modo, value="conservar", command=self.actualizar_destino)
        conservar.pack(anchor="w")
        mover = ttk.Radiobutton(marco, text="Mover todas las tareas a otro proyecto",
                                variable=self.modo, value="mover", command=self.actualizar_destino)
        mover.pack(anchor="w")
        if not self.destinos:
            mover.state(["disabled"])
        self.destino = ttk.Combobox(marco, values=tuple(self.destinos.values()), state="disabled", width=35)
        self.destino.pack(anchor="w", padx=(20, 0), pady=(3, 6))
        ttk.Radiobutton(marco, text="Borrar el proyecto y todas sus tareas",
                        variable=self.modo, value="borrar", command=self.actualizar_destino).pack(anchor="w")
        return conservar

    def buttonbox(self):
        botones = ttk.Frame(self, padding=(10, 0, 10, 10))
        botones.pack(anchor="e")
        ttk.Button(botones, text="Cancelar", command=self.cancel).pack(side="left", padx=4)
        ttk.Button(botones, text="Eliminar proyecto", command=self.ok).pack(side="left", padx=4)
        self.bind("<Escape>", self.cancel)

    def actualizar_destino(self):
        self.destino.configure(state="readonly" if self.modo.get() == "mover" else "disabled")

    def validate(self):
        if self.modo.get() == "mover" and self.destino.current() == -1:
            messagebox.showwarning("Proyecto de destino", "Selecciona el proyecto al que moverás las tareas.", parent=self)
            return False
        if self.modo.get() == "borrar" and self.cantidad:
            return messagebox.askyesno("Confirmar borrado",
                                       f"¿Eliminar «{self.nombre}» y sus {self.cantidad} tareas definitivamente?",
                                       parent=self, default=messagebox.NO)
        return True

    def apply(self):
        modo = self.modo.get()
        destino = tuple(self.destinos)[self.destino.current()] if modo == "mover" else None
        self.result = (modo == "borrar", destino)

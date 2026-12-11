# Gestor de tareas

Aplicación de escritorio para registrar, buscar, editar y eliminar tareas. Cada tarea tiene título y fecha límite obligatorios, descripción opcional, prioridad y estado. Los datos se guardan localmente en SQLite.

## Requisitos

- Python 3.9 o posterior con Tkinter (incluido normalmente en el instalador oficial de Python para Windows).
- No requiere paquetes de terceros.

## Ejecución en Windows

Abre una terminal en esta carpeta y ejecuta:

```powershell
py app.py
```

Si `py` no está disponible, prueba `python app.py`. La base de datos `tareas.db` se crea junto a `app.py` al iniciar. Para editar o cambiar el estado de una tarea, selecciónala, cambia los datos y pulsa **Guardar tarea**. Introduce la fecha como `AAAA-MM-DD`. Las tareas antiguas sin fecha siguen visibles y requieren una fecha al editarse.

Para indicar quién se ocupa de una tarea, pulsa **Asignar encargado**, escribe el nombre y pulsa **Guardar tarea**. Puedes cambiarlo o dejarlo vacío.

En **Proyectos**, escribe un nombre y pulsa **Crear proyecto**. En **Tareas**, puedes elegir ese proyecto o dejar **Sin proyecto**. Para cambiar o quitar la asignación, selecciona la tarea y guarda la nueva opción. La lista y el detalle muestran el proyecto guardado.

Al seleccionar un proyecto, aparecen sus tareas en el panel de la derecha, incluidas las completadas. Haz doble clic sobre una fila para abrir su descripción o usa **Editar tarea** para abrirla en el formulario.

**Buscar** encuentra coincidencias por título, descripción o encargado. Para completar una tarea, selecciónala, cambia **Estado** a **Completada** y pulsa **Guardar tarea**.

Selecciona una tarea y pulsa **Ver descripción**, o haz doble clic en su fila, para leer la descripción completa. En **Tareas** y **Proyectos** puedes ordenar por vencimiento o título y combinar filtros de fecha, estado y prioridad. **Sin vencidas** oculta las tareas atrasadas sin completar. Para ver solo pendientes y en progreso, puedes marcar **Ocultar completadas**.

En **Calendario**, navega por mes y selecciona un día para consultar todos sus vencimientos. El selector permite ver todos los proyectos o uno en particular. Haz doble clic en una tarea del día para abrir su detalle.

En **Proyectos**, selecciona un proyecto y pulsa **Eliminar proyecto**. Puedes dejar las tareas sin proyecto, moverlas juntas a otro proyecto o eliminarlas definitivamente con el proyecto. El borrado de sus tareas solicita una confirmación adicional.

## Pruebas automatizadas

```powershell
py -m unittest -v
```

Las pruebas usan bases temporales y cubren creación, persistencia, edición, cambio de estado, búsqueda, eliminación y validación. Son pruebas de la lógica y la persistencia; la interfaz gráfica requiere pruebas manuales.

## Archivos

- `app.py`: interfaz gráfica.
- `almacen.py`: reglas y almacenamiento SQLite.
- `vistas.py`: filtros, calendario mensual y diálogo para eliminar proyectos.
- `test_almacen.py`: pruebas automatizadas.

No subas `tareas.db` al repositorio si contiene datos personales. Las tareas son locales: no se sincronizan entre equipos y el sistema no incluye usuarios ni notificaciones.

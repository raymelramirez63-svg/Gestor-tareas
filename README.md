# Gestor de tareas

Aplicación de escritorio para registrar, buscar, editar y eliminar tareas. Cada tarea tiene título obligatorio, descripción, prioridad, fecha límite opcional y estado. Los datos se guardan localmente en SQLite.

## Requisitos

- Python 3.9 o posterior con Tkinter (incluido normalmente en el instalador oficial de Python para Windows).
- No requiere paquetes de terceros.

## Ejecución en Windows

Abre una terminal en esta carpeta y ejecuta:

```powershell
py app.py
```

Si `py` no está disponible, prueba `python app.py`. La base de datos `tareas.db` se crea junto a `app.py` al iniciar. Para editar o cambiar el estado de una tarea, selecciónala, cambia los datos y pulsa **Guardar tarea**. La fecha es opcional; si se usa, debe escribirse como `AAAA-MM-DD`.

## Pruebas automatizadas

```powershell
py -m unittest -v
```

Las pruebas usan bases temporales y cubren creación, persistencia, edición, cambio de estado, búsqueda, eliminación y validación. Son pruebas de la lógica y la persistencia; la interfaz gráfica requiere pruebas manuales.

## Archivos

- `app.py`: interfaz gráfica.
- `almacen.py`: reglas y almacenamiento SQLite.
- `test_almacen.py`: pruebas automatizadas.

No subas `tareas.db` al repositorio si contiene datos personales. Las tareas son locales: no se sincronizan entre equipos y el sistema no incluye usuarios ni notificaciones.

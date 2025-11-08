# Programa de Nómina (demo)

Este proyecto contiene un script Python `payroll.py` que:
- Guarda empleados en una base de datos SQLite (`employees.db`).
- Calcula salario bruto, descuento (retención), salario neto.
- Añade comisión (5% si horas>40) y bonificación (8.5% si edad>50).
- Muestra búsquedas dinámicas: empleados mejor pagados y próximos cumpleaños.

Supuestos clave:
- Comisión: si `horas > 40` -> comisión = 5% del salario neto (aplicada una vez).
- Bonificación por edad: si `edad > 50` -> bonificación = 8.5% del salario neto.
- Si aplican ambas, se suman al salario neto.

Uso (PowerShell en Windows):

```powershell
python "c:\Users\USUARIO\Desktop\Sena\Tareas Sena\Matematicas\payroll.py" --demo
```

Opciones útiles:
- `--demo`: inicializa la BD con datos de ejemplo y muestra reportes.
- `--top N`: en modo demo, muestra el top N empleados mejor pagados (por defecto 3).
- `--birthdays D`: en modo demo, muestra cumpleaños en los próximos D días (por defecto 30).

Archivos:
- `payroll.py`: script principal.
- `employees.db`: creado automáticamente en la misma carpeta al ejecutar el script.

Notas: Este proyecto usa SQLite (biblioteca estándar de Python), no necesita paquetes externos.

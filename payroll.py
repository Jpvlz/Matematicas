#!/usr/bin/env python3
"""
Payroll program
- Guarda empleados en SQLite
- Calcula salario bruto, descuento, salario neto, comisión (5% si horas>40), bonificación (8.5% si edad>50)
- Soporta búsquedas dinámicas: top N empleados mejor pagados, próximos cumpleaños
- Modo demo (--demo) crea DB y muestra reportes

Supuestos:
- Comisión: si horas trabajadas > 40 entonces comisión = 5% del salario neto (aplicada una vez)
- Bonificación por edad: si edad > 50 entonces bonificación = 8.5% del salario neto (aplicada una vez)
- Si aplican ambas, se suman a salario neto final (no compounding)

Fecha: 2025
"""

import argparse
import sqlite3
import os
from datetime import datetime, date, timedelta
from typing import List, Dict, Tuple

DB_PATH = os.path.join(os.path.dirname(__file__), "employees.db")

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    hours REAL NOT NULL,
    rate REAL NOT NULL,
    retention_pct REAL NOT NULL,
    birthdate TEXT NOT NULL -- ISO YYYY-MM-DD
);
"""

SAMPLE_EMPLOYEES = [
    ("Ana Pérez", 38, 25.0, 7.0, "1974-11-20"),
    ("Carlos Gómez", 45, 18.5, 6.5, "1980-02-12"),
    ("Luisa Fernández", 50, 30.0, 8.0, "1968-12-05"),
    ("Jorge Ramírez", 42, 22.0, 7.5, "1990-11-25"),
    ("María López", 48, 28.0, 5.0, "1969-01-10")
]

# ----------------- DB layer -----------------

def get_connection(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    return conn


def init_db(db_path: str = DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.executescript(CREATE_TABLE_SQL)
    conn.commit()
    conn.close()


def add_employee(name: str, hours: float, rate: float, retention_pct: float, birthdate: str, db_path: str = DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("INSERT INTO employees (name, hours, rate, retention_pct, birthdate) VALUES (?, ?, ?, ?, ?)",
                (name, hours, rate, retention_pct, birthdate))
    conn.commit()
    conn.close()


def get_all_employees(db_path: str = DB_PATH) -> List[Dict]:
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, name, hours, rate, retention_pct, birthdate FROM employees")
    rows = cur.fetchall()
    conn.close()
    result = []
    for r in rows:
        result.append({
            'id': r[0], 'name': r[1], 'hours': r[2], 'rate': r[3], 'retention_pct': r[4], 'birthdate': r[5]
        })
    return result

# ----------------- Payroll calculations -----------------

def calc_age(birthdate_iso: str, on_date: date = None) -> int:
    if on_date is None:
        on_date = date.today()
    b = datetime.strptime(birthdate_iso, "%Y-%m-%d").date()
    years = on_date.year - b.year - ((on_date.month, on_date.day) < (b.month, b.day))
    return years


def calculate_pay_for_employee(emp: Dict) -> Dict:
    """Return dict with salary breakdown and final net."""
    hours = float(emp['hours'])
    rate = float(emp['rate'])
    retention_pct = float(emp['retention_pct'])

    salario_bruto = hours * rate
    descuento = salario_bruto * (retention_pct / 100.0)
    salario_neto = salario_bruto - descuento

    # Comisión por horas extras: supuestos -> si hours > 40, comisión = 5% del salario neto (una vez)
    comision = 0.0
    if hours > 40:
        comision = salario_neto * 0.05

    # Bonificación por edad > 50 años: 8.5% del salario neto
    edad = calc_age(emp['birthdate'])
    bonificacion = 0.0
    if edad > 50:
        bonificacion = salario_neto * 0.085

    salario_final = salario_neto + comision + bonificacion

    return {
        'id': emp.get('id'),
        'name': emp.get('name'),
        'hours': hours,
        'rate': rate,
        'salario_bruto': round(salario_bruto, 2),
        'descuento': round(descuento, 2),
        'salario_neto': round(salario_neto, 2),
        'comision': round(comision, 2),
        'bonificacion': round(bonificacion, 2),
        'salario_final': round(salario_final, 2),
        'edad': edad,
        'birthdate': emp['birthdate']
    }


def calculate_payroll_for_all(db_path: str = DB_PATH) -> List[Dict]:
    emps = get_all_employees(db_path)
    out = [calculate_pay_for_employee(e) for e in emps]
    return out


def get_total_payroll(db_path: str = DB_PATH) -> float:
    pays = calculate_payroll_for_all(db_path)
    return round(sum(p['salario_final'] for p in pays), 2)

# ----------------- Searches -----------------

def top_paid(n: int = 3, db_path: str = DB_PATH) -> List[Dict]:
    pays = calculate_payroll_for_all(db_path)
    pays_sorted = sorted(pays, key=lambda x: x['salario_final'], reverse=True)
    return pays_sorted[:n]


def upcoming_birthdays(days: int = 30, db_path: str = DB_PATH) -> List[Tuple[Dict, date]]:
    emps = get_all_employees(db_path)
    today = date.today()
    end = today + timedelta(days=days)
    result = []
    for e in emps:
        b = datetime.strptime(e['birthdate'], "%Y-%m-%d").date()
        # next birthday this year or next
        try:
            next_bday = date(today.year, b.month, b.day)
        except ValueError:
            # Feb 29 case -> skip or set to Mar 1
            next_bday = date(today.year, 3, 1)
        if next_bday < today:
            next_bday = date(today.year + 1, b.month, b.day)
        if today <= next_bday <= end:
            result.append((e, next_bday))
    # sort by date
    result.sort(key=lambda x: x[1])
    return result

# ----------------- CLI / Demo -----------------

def populate_sample_data(db_path: str = DB_PATH):
    init_db(db_path)
    # only insert if table empty
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM employees")
    count = cur.fetchone()[0]
    if count == 0:
        for s in SAMPLE_EMPLOYEES:
            cur.execute("INSERT INTO employees (name, hours, rate, retention_pct, birthdate) VALUES (?, ?, ?, ?, ?)", s)
        conn.commit()
    conn.close()


def print_payroll_report(db_path: str = DB_PATH):
    pays = calculate_payroll_for_all(db_path)
    print("\nNómina por empleado:\n")
    for p in pays:
        print(f"{p['id']:>2} | {p['name']:<20} | Bruto: ${p['salario_bruto']:>8} | Descuento: ${p['descuento']:>7} | Neto: ${p['salario_neto']:>8} | Comisión: ${p['comision']:>7} | Bonif: ${p['bonificacion']:>7} | Final: ${p['salario_final']:>8}")
    total = get_total_payroll(db_path)
    print(f"\nTotal nómina empresa: ${total}\n")


def print_top_paid(n: int = 3, db_path: str = DB_PATH):
    top = top_paid(n, db_path)
    print(f"Top {n} empleados mejor pagados:")
    for p in top:
        print(f" - {p['name']}: ${p['salario_final']}")
    print()


def print_upcoming_birthdays(days: int = 30, db_path: str = DB_PATH):
    ups = upcoming_birthdays(days, db_path)
    if not ups:
        print(f"No hay cumpleaños en los próximos {days} días.\n")
        return
    print(f"Cumpleaños en los próximos {days} días:")
    for e, d in ups:
        print(f" - {e['name']} -> {e['birthdate']} (celebra el {d.isoformat()})")
    print()


def parse_args():
    parser = argparse.ArgumentParser(description='Programa de nómina (demo con SQLite)')
    parser.add_argument('--demo', action='store_true', help='Poblar DB con datos de ejemplo e imprimir reportes')
    parser.add_argument('--top', type=int, default=3, help='Mostrar top N empleados mejor pagados (solo demo)')
    parser.add_argument('--birthdays', type=int, default=30, help='Buscar cumpleaños en los próximos X días (solo demo)')
    return parser.parse_args()


def main():
    args = parse_args()
    if args.demo:
        print("Inicializando DB y datos de ejemplo...")
        populate_sample_data()
        print_payroll_report()
        print_top_paid(args.top)
        print_upcoming_birthdays(args.birthdays)
    else:
        print("Ejecuta con --demo para poblar DB con datos de ejemplo y mostrar reportes.\n")


if __name__ == '__main__':
    main()

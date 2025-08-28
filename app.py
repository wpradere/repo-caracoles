#!/usr/bin/env python3.13
# -*- coding: utf-8 -*-
"""
ECL - Calculadora de Alertas Financieras
Requerido: Python 3.13 (donde está instalado Flask)
Ejecutar con: py -3.13 app.py
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from functools import wraps
import os
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
import requests
import re
from bs4 import BeautifulSoup
import time

app = Flask(__name__)
app.secret_key = 'maxfin_super_secret_key_2024_ecl_calculator'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)

# Configuración de la base de datos
# Para Hostinger: usar ruta relativa
DATABASE = 'usuarios.db'

def init_db():
    """Inicializar la base de datos con tabla de usuarios y alertas RSI"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Tabla de usuarios
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            nombre_completo TEXT NOT NULL,
            empresa TEXT,
            fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
            ultimo_acceso DATETIME,
            activo BOOLEAN DEFAULT 1
        )
    ''')
    
    # Tabla de alertas RSI
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alertas_rsi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            nombre_alerta TEXT NOT NULL,
            tipo_alerta TEXT NOT NULL,
            valor_umbral REAL NOT NULL,
            activa BOOLEAN DEFAULT 1,
            fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
            fecha_ultima_notificacion DATETIME,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
    ''')
    
    # Crear usuario admin por defecto
    admin_password = generate_password_hash('admin123')
    cursor.execute('''
        INSERT OR IGNORE INTO usuarios (username, password_hash, email, nombre_completo, empresa)
        VALUES (?, ?, ?, ?, ?)
    ''', ('admin', admin_password, 'admin@maxfin.com', 'Administrador', 'Max Fin SAS'))
    
    conn.commit()
    conn.close()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Función para obtener datos TRM desde datos.gov.co
def obtener_trm_historica():
    """Obtener datos históricos de TRM desde datos.gov.co"""
    try:
        # URL de la API de datos.gov.co para TRM
        url = "https://www.datos.gov.co/resource/32sa-8pi3.json"
        
        # Parámetros para obtener los últimos 100 registros
        params = {
            '$limit': 100,
            '$order': 'vigenciadesde DESC'
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        if not data:
            return None
            
        # Convertir a DataFrame
        df = pd.DataFrame(data)
        
        # Limpiar y convertir datos
        df['fecha'] = pd.to_datetime(df['vigenciadesde'])
        df['valor'] = pd.to_numeric(df['valor'], errors='coerce')
        
        # Filtrar valores válidos
        df = df.dropna(subset=['valor'])
        df = df.sort_values('fecha')
        
        return df[['fecha', 'valor']].reset_index(drop=True)
        
    except Exception as e:
        print(f"Error obteniendo TRM: {e}")
        return None

def calcular_rsi(precios, periodo=14):
    """Calcular RSI (Relative Strength Index)"""
    deltas = np.diff(precios)
    ganancia = np.where(deltas > 0, deltas, 0)
    perdida = np.where(deltas < 0, -deltas, 0)
    
    ganancia_promedio = pd.Series(ganancia).rolling(window=periodo).mean()
    perdida_promedio = pd.Series(perdida).rolling(window=periodo).mean()
    
    rs = ganancia_promedio / perdida_promedio
    rsi = 100 - (100 / (1 + rs))
    
    return rsi.fillna(50)

def calcular_medias_moviles(precios, ventana_corta=10, ventana_larga=20):
    """Calcular medias móviles"""
    mm_corta = pd.Series(precios).rolling(window=ventana_corta).mean()
    mm_larga = pd.Series(precios).rolling(window=ventana_larga).mean()
    return mm_corta, mm_larga

def calcular_bandas_bollinger(precios, ventana=20, desviaciones=2):
    """Calcular Bandas de Bollinger"""
    media = pd.Series(precios).rolling(window=ventana).mean()
    std = pd.Series(precios).rolling(window=ventana).std()
    
    banda_superior = media + (std * desviaciones)
    banda_inferior = media - (std * desviaciones)
    
    return banda_superior, media, banda_inferior

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM usuarios WHERE username = ? AND activo = 1',
            (username,)
        ).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['nombre_completo'] = user['nombre_completo']
            session.permanent = True
            
            # Actualizar último acceso
            conn = get_db_connection()
            conn.execute(
                'UPDATE usuarios SET ultimo_acceso = ? WHERE id = ?',
                (datetime.now(), user['id'])
            )
            conn.commit()
            conn.close()
            
            return redirect(url_for('dashboard'))
        else:
            flash('Usuario o contraseña incorrectos')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/calculadora')
@login_required
def calculadora():
    return render_template('calculadora_original.html')

@app.route('/calcular', methods=['POST'])
@login_required
def calcular():
    try:
        # Obtener parámetros del formulario
        ventana_rsi = int(request.form.get('ventana_rsi', 14))
        limite_sobrecompra = float(request.form.get('limite_sobrecompra', 70))
        limite_sobreventa = float(request.form.get('limite_sobreventa', 30))
        ventana_corta = int(request.form.get('ventana_corta', 10))
        ventana_larga = int(request.form.get('ventana_larga', 20))
        
        # Obtener datos TRM
        df_trm = obtener_trm_historica()
        
        if df_trm is None or len(df_trm) < ventana_larga:
            return jsonify({
                'error': 'No se pudieron obtener suficientes datos de TRM'
            }), 400
        
        precios = df_trm['valor'].values
        fechas = df_trm['fecha'].dt.strftime('%Y-%m-%d').tolist()
        
        # Calcular indicadores
        rsi = calcular_rsi(precios, ventana_rsi)
        mm_corta, mm_larga = calcular_medias_moviles(precios, ventana_corta, ventana_larga)
        banda_sup, banda_med, banda_inf = calcular_bandas_bollinger(precios)
        
        # Análisis actual
        precio_actual = precios[-1]
        rsi_actual = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50
        
        # Determinar señal
        if rsi_actual > limite_sobrecompra:
            senal = "VENTA"
            color_senal = "danger"
        elif rsi_actual < limite_sobreventa:
            senal = "COMPRA"
            color_senal = "success"
        else:
            senal = "NEUTRAL"
            color_senal = "warning"
        
        # Análisis de tendencia
        if len(mm_corta) > 1 and len(mm_larga) > 1:
            if mm_corta.iloc[-1] > mm_larga.iloc[-1]:
                tendencia = "ALCISTA"
            else:
                tendencia = "BAJISTA"
        else:
            tendencia = "NEUTRAL"
        
        # Preparar datos para gráficas
        datos_graficas = {
            'fechas': fechas[-50:],  # Últimos 50 días
            'precios': precios[-50:].tolist(),
            'rsi': rsi.iloc[-50:].fillna(50).tolist(),
            'mm_corta': mm_corta.iloc[-50:].fillna(0).tolist(),
            'mm_larga': mm_larga.iloc[-50:].fillna(0).tolist(),
            'banda_superior': banda_sup.iloc[-50:].fillna(0).tolist(),
            'banda_media': banda_med.iloc[-50:].fillna(0).tolist(),
            'banda_inferior': banda_inf.iloc[-50:].fillna(0).tolist()
        }
        
        resultado = {
            'precio_actual': round(precio_actual, 2),
            'rsi_actual': round(rsi_actual, 2),
            'senal': senal,
            'color_senal': color_senal,
            'tendencia': tendencia,
            'limite_sobrecompra': limite_sobrecompra,
            'limite_sobreventa': limite_sobreventa,
            'datos_graficas': datos_graficas,
            'fecha_actualizacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return jsonify(resultado)
        
    except Exception as e:
        return jsonify({'error': f'Error en el cálculo: {str(e)}'}), 500

@app.route('/perfil')
@login_required
def perfil():
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM usuarios WHERE id = ?',
        (session['user_id'],)
    ).fetchone()
    conn.close()
    
    return render_template('perfil.html', user=user)

@app.route('/editar_perfil', methods=['GET', 'POST'])
@login_required
def editar_perfil():
    if request.method == 'POST':
        nombre_completo = request.form['nombre_completo']
        email = request.form['email']
        empresa = request.form['empresa']
        
        conn = get_db_connection()
        conn.execute(
            'UPDATE usuarios SET nombre_completo = ?, email = ?, empresa = ? WHERE id = ?',
            (nombre_completo, email, empresa, session['user_id'])
        )
        conn.commit()
        conn.close()
        
        session['nombre_completo'] = nombre_completo
        flash('Perfil actualizado correctamente')
        return redirect(url_for('perfil'))
    
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM usuarios WHERE id = ?',
        (session['user_id'],)
    ).fetchone()
    conn.close()
    
    return render_template('editar_perfil.html', user=user)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

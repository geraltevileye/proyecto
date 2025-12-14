
@app.route('/reservas/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_reserva(id):
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_reservas'))
    
    reserva = Reserva.query.get_or_404(id)
    pasajeros = Pasajero.query.all()
    vuelos = Vuelo.query.all()
    
    if request.method == 'POST':
        try:
            vuelo_anterior_id = reserva.vuelo_id
            vuelo_nuevo_id = int(request.form['vuelo_id'])
            
            if vuelo_anterior_id != vuelo_nuevo_id:
                vuelo_anterior = Vuelo.query.get(vuelo_anterior_id)
                if vuelo_anterior:
                    vuelo_anterior.asientos_disponibles += 1
                
                vuelo_nuevo = Vuelo.query.get(vuelo_nuevo_id)
                if vuelo_nuevo.asientos_disponibles <= 0:
                    flash('No hay asientos disponibles en este vuelo', 'danger')
                    return redirect(url_for('editar_reserva', id=id))
                
                vuelo_nuevo.asientos_disponibles -= 1
            
            reserva.pasajero_id = int(request.form['pasajero_id'])
            reserva.vuelo_id = vuelo_nuevo_id
            reserva.clase = request.form['clase']
            reserva.asiento = request.form.get('asiento', '')
            reserva.estado = request.form.get('estado', 'Confirmada')
            reserva.precio = float(request.form.get('precio', 0))
            
            db.session.commit()
            
            registrar_log('ACTUALIZACIÓN', 'reservas', reserva.id,
                         f'Reserva {reserva.codigo_reserva} actualizada')
            flash('Reserva actualizada exitosamente', 'success')
            return redirect(url_for('listar_reservas'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar reserva: {str(e)}', 'danger')
    
    return render_template('reserva_form.html', 
                         reserva=reserva, 
                         pasajeros=pasajeros, 
                         vuelos=vuelos, 
                         accion='Editar')

# ---------- CONSULTAS DETALLADAS ----------
@app.route('/consultas/pasajero/<int:id>')
@login_required
def detalle_pasajero(id):
    """Ver detalles completos de un pasajero y sus reservas"""
    pasajero = Pasajero.query.get_or_404(id)
    reservas = Reserva.query.filter_by(pasajero_id=id).all()
    
    registrar_log('CONSULTA_DETALLE', 'pasajeros', id, 
                 f'Consultó detalles del pasajero {pasajero.nombres}')
    return render_template('detalle_pasajero.html', pasajero=pasajero, reservas=reservas)

@app.route('/consultas/vuelo/<int:id>')
@login_required
def detalle_vuelo(id):
    """Ver detalles de un vuelo y sus pasajeros"""
    vuelo = Vuelo.query.get_or_404(id)
    reservas = Reserva.query.filter_by(vuelo_id=id).all()
    
    registrar_log('CONSULTA_DETALLE', 'vuelos', id, 
                 f'Consultó detalles del vuelo {vuelo.numero_vuelo}')
    return render_template('detalle_vuelo.html', vuelo=vuelo, reservas=reservas)

@app.route('/consultas/reserva/<int:id>')
@login_required
def detalle_reserva(id):
    """Ver detalles completos de una reserva"""
    reserva = Reserva.query.get_or_404(id)
    
    registrar_log('CONSULTA_DETALLE', 'reservas', id, 
                 f'Consultó detalles de la reserva {reserva.codigo_reserva}')
    return render_template('detalle_reserva.html', reserva=reserva)

@app.route('/consultas/buscar')
@login_required
def buscar():
    """Búsqueda global en el sistema"""
    query = request.args.get('q', '').strip()
    resultados = {}
    
    if query:
        # Buscar en pasajeros
        resultados['pasajeros'] = Pasajero.query.filter(
            (Pasajero.nombres.ilike(f'%{query}%')) |
            (Pasajero.apellidos.ilike(f'%{query}%')) |
            (Pasajero.pasaporte.ilike(f'%{query}%'))
        ).limit(10).all()
        
        # Buscar en vuelos
        resultados['vuelos'] = Vuelo.query.filter(
            (Vuelo.numero_vuelo.ilike(f'%{query}%')) |
            (Vuelo.origen.ilike(f'%{query}%')) |
            (Vuelo.destino.ilike(f'%{query}%'))
        ).limit(10).all()
        
        # Buscar en reservas
        resultados['reservas'] = Reserva.query.filter(
            Reserva.codigo_reserva.ilike(f'%{query}%')
        ).limit(10).all()
        
        registrar_log('BUSQUEDA', detalles=f'Buscó: {query}')
    
    return render_template('buscar.html', query=query, resultados=resultados)

# ---------- REPORTES ----------
@app.route('/reportes/reservas-por-clase')
@login_required
def reporte_clases():
    if current_user.rol == 'consulta':
        flash('No tienes permiso para acceder a reportes', 'danger')
        return redirect(url_for('dashboard'))
    
    # Contar reservas por clase
    clases = db.session.query(
        Reserva.clase,
        db.func.count(Reserva.id).label('cantidad'),
        db.func.sum(Reserva.precio).label('total')
    ).group_by(Reserva.clase).all()
    
    registrar_log('REPORTE', detalles='Generó reporte por clase')
    return render_template('reporte_clases.html', clases=clases)

@app.route('/reportes/vuelos-populares')
@login_required
def reporte_vuelos_populares():
    if current_user.rol == 'consulta':
        flash('No tienes permiso para acceder a reportes', 'danger')
        return redirect(url_for('dashboard'))
    
    # Vuelos con más reservas
    vuelos_populares = db.session.query(
        Vuelo.numero_vuelo,
        Vuelo.origen,
        Vuelo.destino,
        db.func.count(Reserva.id).label('reservas')
    ).join(Reserva, Vuelo.id == Reserva.vuelo_id)\
     .group_by(Vuelo.id)\
     .order_by(db.desc('reservas'))\
     .limit(10).all()
    
    registrar_log('REPORTE', detalles='Generó reporte de vuelos populares')
    return render_template('reporte_vuelos_populares.html', vuelos=vuelos_populares)


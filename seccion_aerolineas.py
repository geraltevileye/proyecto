
# ---------- CONSULTAS DETALLADAS PARA AEROLÍNEAS ----------
@app.route('/aerolineas/detalle/<int:id>')
@login_required
def detalle_aerolinea(id):
    """Ver detalles completos de una aerolínea y sus vuelos"""
    aerolinea = Aerolinea.query.get_or_404(id)
    vuelos = Vuelo.query.filter_by(aerolinea_id=id).all()
    
    registrar_log('CONSULTA_DETALLE', 'aerolineas', id, 
                 f'Consultó detalles de la aerolínea {aerolinea.codigo}')
    return render_template('detalle_aerolinea.html', aerolinea=aerolinea, vuelos=vuelos)

# ---------- VUELOS ----------
@app.route('/vuelos')
@login_required
def listar_vuelos():
    vuelos = Vuelo.query.all()
    registrar_log('CONSULTA', 'vuelos', detalles='Consultó lista de vuelos')
    return render_template('vuelos.html', vuelos=vuelos)

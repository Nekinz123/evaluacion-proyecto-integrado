import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './styles.css'

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const API_URL = `${API_BASE}/api`

function formatError(data) {
  if (!data) return 'Ocurrió un error en la solicitud.'
  if (typeof data === 'string') return data
  if (data.error) {
    return typeof data.error === 'string' ? data.error : JSON.stringify(data.error)
  }
  if (data.detail) {
    return typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
  }

  const parts = Object.entries(data).map(([key, value]) => {
    const text = Array.isArray(value)
      ? value.join(', ')
      : typeof value === 'object'
        ? JSON.stringify(value)
        : String(value)
    return `${key}: ${text}`
  })

  return parts.length ? parts.join(' | ') : 'Ocurrió un error en la solicitud.'
}

async function apiFetch(path, options = {}, token = null) {
  const headers = { ...(options.headers || {}) }

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
  }

  if (token) {
    headers.Authorization = token
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
  })

  const text = await response.text()
  let data = null

  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = { error: text || 'Respuesta inválida del servidor' }
  }

  if (!response.ok) {
    throw new Error(formatError(data))
  }

  return data
}

function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem('nuam_user'))
  } catch {
    return null
  }
}

function App() {
  const [token, setToken] = useState(localStorage.getItem('nuam_token'))
  const [user, setUser] = useState(getStoredUser())
  const [page, setPage] = useState('calificaciones')
  const [error, setError] = useState('')

  function saveSession(newToken, newUser) {
    localStorage.setItem('nuam_token', newToken)
    localStorage.setItem('nuam_user', JSON.stringify(newUser))
    setToken(newToken)
    setUser(newUser)
  }

  async function logout() {
    try {
      if (token) {
        await apiFetch('/logout/', {
          method: 'POST',
          body: JSON.stringify({ token }),
        })
      }
    } catch {
      // Aunque el servidor falle, eliminamos la sesión local.
    }

    localStorage.removeItem('nuam_token')
    localStorage.removeItem('nuam_user')
    setToken(null)
    setUser(null)
    setPage('calificaciones')
  }

  useEffect(() => {
    if (!token) return

    apiFetch('/me/', {}, token)
      .then((currentUser) => {
        setUser(currentUser)
        localStorage.setItem('nuam_user', JSON.stringify(currentUser))
      })
      .catch(() => logout())
  }, [token])

  if (!token || !user) {
    return <Login onLogin={saveSession} setError={setError} error={error} />
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">N</div>
          <div>
            <strong>NUAM</strong>
            <span>Mantenedor tributario</span>
          </div>
        </div>

        <div className="user-area">
          <div className="user-info">
            <strong>{user.nombre}</strong>
            <span>{user.rol === 'ADMIN' ? 'Administrador' : 'Corredor'}</span>
          </div>
          <button className="button secondary" onClick={logout}>Cerrar sesión</button>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar">
          <p className="menu-title">MENÚ</p>
          <NavButton active={page === 'calificaciones'} onClick={() => setPage('calificaciones')}>
            Calificaciones
          </NavButton>
          <NavButton active={page === 'carga'} onClick={() => setPage('carga')}>
            Carga masiva
          </NavButton>
          <NavButton active={page === 'declaraciones'} onClick={() => setPage('declaraciones')}>
            Declaraciones
          </NavButton>
          {user.rol === 'ADMIN' && (
            <NavButton active={page === 'usuarios'} onClick={() => setPage('usuarios')}>
              Usuarios
            </NavButton>
          )}
          {user.rol === 'ADMIN' && (
            <NavButton active={page === 'auditoria'} onClick={() => setPage('auditoria')}>
              Auditoría
            </NavButton>
          )}
        </aside>

        <main className="content">
          {page === 'calificaciones' && (
            <Calificaciones token={token} user={user} setError={setError} />
          )}
          {page === 'carga' && (
            <CargaMasiva token={token} user={user} />
          )}
          {page === 'declaraciones' && (
            <Declaraciones token={token} user={user} />
          )}
          {page === 'usuarios' && user.rol === 'ADMIN' && (
            <Usuarios token={token} user={user} />
          )}
          {page === 'auditoria' && user.rol === 'ADMIN' && (
            <Auditoria token={token} />
          )}
        </main>
      </div>

      {error && (
        <div className="toast error-toast">
          <span>{error}</span>
          <button onClick={() => setError('')}>×</button>
        </div>
      )}
    </div>
  )
}

function NavButton({ children, active, onClick }) {
  return (
    <button className={`nav-button ${active ? 'active' : ''}`} onClick={onClick}>
      {children}
    </button>
  )
}

function Login({ onLogin, error, setError }) {
  const [modo, setModo] = useState('login')
  const [nombre, setNombre] = useState('')
  const [nombre_usuario, setNombreUsuario] = useState('')
  const [contrasenia, setContrasenia] = useState('')
  const [confirmacion, setConfirmacion] = useState('')
  const [loading, setLoading] = useState(false)
  const esRegistro = modo === 'registro'

  function cambiarModo(nuevoModo) {
    setModo(nuevoModo)
    setError('')
    setContrasenia('')
    setConfirmacion('')
  }

  async function submit(event) {
    event.preventDefault()
    setError('')

    if (esRegistro && contrasenia !== confirmacion) {
      setError('Las contraseñas no coinciden')
      return
    }

    setLoading(true)

    try {
      const data = await apiFetch(esRegistro ? '/registro/' : '/login/', {
        method: 'POST',
        body: JSON.stringify(
          esRegistro
            ? { nombre, nombre_usuario, contrasenia }
            : { nombre_usuario, contrasenia }
        ),
      })

      onLogin(data.token, data.usuario)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-brand">N</div>
        <h1>{esRegistro ? 'Crear cuenta' : 'NUAM'}</h1>
        <p className="login-subtitle">
          {esRegistro
            ? 'Regístrate para comenzar a usar el mantenedor'
            : 'Mantenedor de calificaciones tributarias'}
        </p>

        <form onSubmit={submit} className="form-stack">
          {esRegistro && (
            <label>
              Nombre
              <input
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                placeholder="Ingresa tu nombre"
                autoComplete="name"
                required
              />
            </label>
          )}

          <label>
            Usuario
            <input
              value={nombre_usuario}
              onChange={(e) => setNombreUsuario(e.target.value)}
              placeholder="Ingresa tu usuario"
              autoComplete="username"
              required
            />
          </label>

          <label>
            Contraseña
            <input
              type="password"
              value={contrasenia}
              onChange={(e) => setContrasenia(e.target.value)}
              placeholder="Ingresa tu contraseña"
              autoComplete={esRegistro ? 'new-password' : 'current-password'}
              minLength={esRegistro ? 6 : undefined}
              required
            />
          </label>

          {esRegistro && (
            <label>
              Confirmar contraseña
              <input
                type="password"
                value={confirmacion}
                onChange={(e) => setConfirmacion(e.target.value)}
                placeholder="Repite tu contraseña"
                autoComplete="new-password"
                minLength={6}
                required
              />
            </label>
          )}

          <button className="button primary full" disabled={loading}>
            {loading
              ? (esRegistro ? 'Creando cuenta...' : 'Ingresando...')
              : (esRegistro ? 'Crear cuenta' : 'Ingresar')}
          </button>

          <button
            type="button"
            className="button secondary full"
            onClick={() => cambiarModo(esRegistro ? 'login' : 'registro')}
          >
            {esRegistro ? 'Volver al inicio de sesión' : 'Registrarse'}
          </button>

          {esRegistro && (
            <p className="info-text login-note">
              Las cuentas nuevas se crean con rol Corredor.
            </p>
          )}
        </form>

        {error && <div className="form-error">{error}</div>}
      </div>
    </div>
  )
}

function Calificaciones({ token, user }) {
  const [records, setRecords] = useState([])
  const [filters, setFilters] = useState({ emisor: '', anio: '', criterio: '' })
  const [loading, setLoading] = useState(false)
  const [modal, setModal] = useState(null)
  const [message, setMessage] = useState('')

  async function loadRecords(customFilters = filters) {
    setLoading(true)
    setMessage('')

    try {
      const params = new URLSearchParams()
      if (customFilters.emisor) params.set('emisor', customFilters.emisor)
      if (customFilters.anio) params.set('anio', customFilters.anio)
      if (customFilters.criterio) params.set('criterio', customFilters.criterio)

      const query = params.toString() ? `?${params.toString()}` : ''
      const data = await apiFetch(`/calificaciones/${query}`, {}, token)
      setRecords(Array.isArray(data) ? data : data.results || [])
    } catch (err) {
      setMessage(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRecords()
  }, [])

  async function deleteRecord(id) {
    if (!window.confirm('¿Eliminar esta calificación?')) return

    try {
      await apiFetch(`/calificaciones/${id}/`, { method: 'DELETE' }, token)
      await loadRecords()
    } catch (err) {
      setMessage(err.message)
    }
  }

  function clearFilters() {
    const empty = { emisor: '', anio: '', criterio: '' }
    setFilters(empty)
    loadRecords(empty)
  }

  return (
    <>
      <PageHeader
        title="Calificaciones tributarias"
        description={user.rol === 'ADMIN'
          ? 'Consulta y administra las calificaciones de todos los corredores.'
          : 'Ingresa y mantiene tus calificaciones tributarias.'}
        action={(
          <button className="button primary" onClick={() => setModal({ type: 'create' })}>
            + Nueva calificación
          </button>
        )}
      />

      <section className="panel filter-panel">
        <div className="filter-grid">
          <label>
            Emisor
            <input
              value={filters.emisor}
              onChange={(e) => setFilters({ ...filters, emisor: e.target.value })}
              placeholder="Buscar emisor"
            />
          </label>
          <label>
            Año
            <input
              type="number"
              value={filters.anio}
              onChange={(e) => setFilters({ ...filters, anio: e.target.value })}
              placeholder="2025"
            />
          </label>
          <label>
            Criterio
            <select
              value={filters.criterio}
              onChange={(e) => setFilters({ ...filters, criterio: e.target.value })}
            >
              <option value="">Todos</option>
              <option value="MONTO">Monto</option>
              <option value="FACTOR">Factor</option>
            </select>
          </label>
          <div className="filter-actions">
            <button className="button primary" onClick={() => loadRecords()}>Buscar</button>
            <button className="button secondary" onClick={clearFilters}>Limpiar</button>
          </div>
        </div>
      </section>

      {message && <div className="inline-message">{message}</div>}

      <section className="panel table-panel">
        <div className="panel-title-row">
          <div>
            <h2>Registros</h2>
            <span>{records.length} registro(s)</span>
          </div>
        </div>

        {loading ? (
          <div className="empty-state">Cargando calificaciones...</div>
        ) : records.length === 0 ? (
          <div className="empty-state">No hay calificaciones para mostrar.</div>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  {user.rol === 'ADMIN' && <th>Usuario</th>}
                  <th>Emisor</th>
                  <th>Año</th>
                  <th>Criterio</th>
                  <th>Valor</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>{record.codigo || record.id}</td>
                    {user.rol === 'ADMIN' && (
                      <td>{record.usuario_nombre || record.usuario}</td>
                    )}
                    <td>{record.emisor}</td>
                    <td>{record.anio}</td>
                    <td><span className="badge">{record.criterio}</span></td>
                    <td>{record.valor}</td>
                    <td className="actions-cell">
                      <button className="link-button" onClick={() => setModal({ type: 'edit', record })}>Editar</button>
                      <button className="link-button danger" onClick={() => deleteRecord(record.id)}>Eliminar</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modal && (
        <CalificacionModal
          token={token}
          user={user}
          record={modal.record}
          mode={modal.type}
          onClose={() => setModal(null)}
          onSaved={() => {
            setModal(null)
            loadRecords()
          }}
        />
      )}
    </>
  )
}

function CalificacionModal({ token, user, record, mode, onClose, onSaved }) {
  const esAdmin = user.rol === 'ADMIN'
  const [form, setForm] = useState({
    codigo: record?.codigo || '',
    emisor: record?.emisor || '',
    anio: record?.anio ?? new Date().getFullYear(),
    criterio: record?.criterio || 'MONTO',
    valor: record?.valor ?? '',
    usuario_id: record?.usuario ?? '',
  })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  function change(field, value) {
    setForm({ ...form, [field]: value })
  }

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      const body = {
        codigo: form.codigo,
        emisor: form.emisor,
        anio: Number(form.anio),
        criterio: form.criterio,
        valor: form.valor,
      }

      const cambiaUsuario = esAdmin
        && form.usuario_id
        && (mode === 'create' || String(form.usuario_id) !== String(record?.usuario ?? ''))

      if (cambiaUsuario) {
        body.usuario_id = Number(form.usuario_id)
      }

      const path = mode === 'edit'
        ? `/calificaciones/${record.id}/`
        : '/calificaciones/'

      await apiFetch(path, {
        method: mode === 'edit' ? 'PUT' : 'POST',
        body: JSON.stringify(body),
      }, token)

      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title={mode === 'edit' ? 'Editar calificación' : 'Nueva calificación'} onClose={onClose}>
      <form className="form-stack" onSubmit={submit}>
        <label>
          ID
          <input value={form.codigo} onChange={(e) => change('codigo', e.target.value)} required />
        </label>
        <label>
          Emisor
          <input value={form.emisor} onChange={(e) => change('emisor', e.target.value)} required />
        </label>
        {esAdmin && (
          <UsuarioSelect
            token={token}
            value={form.usuario_id}
            onChange={(value) => change('usuario_id', value)}
            label="Asignar a corredor"
          />
        )}
        <div className="two-columns">
          <label>
            Año
            <input type="number" value={form.anio} onChange={(e) => change('anio', e.target.value)} required />
          </label>
          <label>
            Criterio
            <select value={form.criterio} onChange={(e) => change('criterio', e.target.value)}>
              <option value="MONTO">Monto</option>
              <option value="FACTOR">Factor</option>
            </select>
          </label>
        </div>
        <label>
          Valor
          <input type="number" step="0.01" min="0" value={form.valor} onChange={(e) => change('valor', e.target.value)} required />
        </label>
        {error && <div className="form-error">{error}</div>}
        <div className="modal-actions">
          <button type="button" className="button secondary" onClick={onClose}>Cancelar</button>
          <button className="button primary" disabled={saving}>{saving ? 'Guardando...' : 'Guardar'}</button>
        </div>
      </form>
    </Modal>
  )
}

function UsuarioSelect({ token, value, onChange, label = 'Usuario destino' }) {
  const [usuarios, setUsuarios] = useState([])

  useEffect(() => {
    apiFetch('/usuarios/', {}, token)
      .then((data) => {
        const lista = Array.isArray(data) ? data : data.results || []
        setUsuarios(lista.filter((item) => item.rol === 'CORREDOR'))
      })
      .catch(() => setUsuarios([]))
  }, [token])

  return (
    <label>
      {label}
      <select value={String(value ?? '')} onChange={(e) => onChange(e.target.value)}>
        <option value="">Sin asignar (usuario actual)</option>
        {usuarios.map((item) => (
          <option key={item.id} value={item.id}>
            {item.nombre} ({item.nombre_usuario})
          </option>
        ))}
      </select>
    </label>
  )
}

function CargaMasiva({ token, user }) {
  const esAdmin = user.rol === 'ADMIN'
  const [file, setFile] = useState(null)
  const [usuarioId, setUsuarioId] = useState('')
  const [result, setResult] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function upload(event) {
    event.preventDefault()
    if (!file) {
      setError('Selecciona un archivo CSV.')
      return
    }

    setLoading(true)
    setError('')
    setResult('')

    const formData = new FormData()
    formData.append('archivo', file)
    if (esAdmin && usuarioId) {
      formData.append('usuario_id', usuarioId)
    }

    try {
      const data = await apiFetch('/carga/', {
        method: 'POST',
        body: formData,
      }, token)

      setResult(
        `${data.mensaje}. Registros: ${data.registros}. Creados: ${data.creados}. Actualizados: ${data.actualizados}.`
      )
      setFile(null)
      event.target.reset()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <PageHeader
        title="Carga masiva"
        description={esAdmin
          ? 'Importa calificaciones para ti o para un corredor específico.'
          : 'Actualiza o agrega tus calificaciones mediante un archivo CSV.'}
      />

      <section className="panel upload-panel">
        <div className="upload-icon">↑</div>
        <h2>Importar archivo</h2>
        <p>Selecciona un CSV con las columnas: <strong>ID, Emisor, Año, Criterio, Valor</strong>.</p>

        <form onSubmit={upload}>
          {esAdmin && (
            <UsuarioSelect
              token={token}
              value={usuarioId}
              onChange={setUsuarioId}
              label="Importar para"
            />
          )}
          <label className="file-input">
            <span>{file ? file.name : 'Seleccionar archivo CSV'}</span>
            <input type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files[0] || null)} />
          </label>
          <button className="button primary" disabled={loading}>
            {loading ? 'Procesando...' : 'Cargar archivo'}
          </button>
        </form>

        {result && <div className="success-box">{result}</div>}
        {error && <div className="form-error">{error}</div>}
      </section>

      <section className="panel info-panel">
        <h2>Formato esperado</h2>
        <pre>{`ID,Emisor,Año,Criterio,Valor
CT-001,Empresa A,2025,MONTO,500000
CT-002,Empresa B,2025,FACTOR,0.25`}</pre>
        <p>Si el ID ya pertenece a una calificación del usuario destino, sus datos se actualizan. Si no existe, se crea un nuevo registro.</p>
      </section>
    </>
  )
}

function Declaraciones({ token, user }) {
  const [records, setRecords] = useState([])
  const [filters, setFilters] = useState({ emisor: '', anio: '' })
  const [loading, setLoading] = useState(false)
  const [modal, setModal] = useState(null)
  const [message, setMessage] = useState('')

  async function load(custom = filters) {
    setLoading(true)
    setMessage('')
    try {
      const params = new URLSearchParams()
      if (custom.emisor) params.set('emisor', custom.emisor)
      if (custom.anio) params.set('anio', custom.anio)
      const query = params.toString() ? `?${params.toString()}` : ''
      const data = await apiFetch(`/declaraciones/${query}`, {}, token)
      setRecords(Array.isArray(data) ? data : data.results || [])
    } catch (err) {
      setMessage(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function deleteRecord(id) {
    if (!window.confirm('¿Eliminar esta declaración jurada?')) return

    try {
      await apiFetch(`/declaraciones/${id}/`, { method: 'DELETE' }, token)
      await load()
    } catch (err) {
      setMessage(err.message)
    }
  }

  return (
    <>
      <PageHeader
        title="Declaraciones juradas"
        description={user.rol === 'ADMIN'
          ? 'Consulta y administra las declaraciones de todos los corredores.'
          : 'Consulta y mantiene tus declaraciones de años anteriores.'}
        action={<button className="button primary" onClick={() => setModal({ type: 'create' })}>+ Nueva declaración</button>}
      />

      <section className="panel filter-panel">
        <div className="filter-grid declaration-filter">
          <label>
            Emisor
            <input value={filters.emisor} onChange={(e) => setFilters({ ...filters, emisor: e.target.value })} placeholder="Buscar emisor" />
          </label>
          <label>
            Año
            <input type="number" value={filters.anio} onChange={(e) => setFilters({ ...filters, anio: e.target.value })} placeholder="2024" />
          </label>
          <div className="filter-actions">
            <button className="button primary" onClick={() => load()}>Buscar</button>
            <button className="button secondary" onClick={() => { const empty = { emisor: '', anio: '' }; setFilters(empty); load(empty) }}>Limpiar</button>
          </div>
        </div>
      </section>

      {message && <div className="inline-message">{message}</div>}

      <section className="panel table-panel">
        <div className="panel-title-row">
          <div>
            <h2>Declaraciones</h2>
            <span>{records.length} registro(s)</span>
          </div>
        </div>

        {loading ? <div className="empty-state">Cargando...</div> : records.length === 0 ? <div className="empty-state">No hay declaraciones para mostrar.</div> : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  {user.rol === 'ADMIN' && <th>Usuario</th>}
                  <th>Emisor</th>
                  <th>Año</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>{record.id}</td>
                    {user.rol === 'ADMIN' && (
                      <td>{record.usuario_nombre || record.usuario}</td>
                    )}
                    <td>{record.emisor}</td>
                    <td>{record.anio}</td>
                    <td className="actions-cell">
                      <button className="link-button" onClick={() => setModal({ type: 'edit', record })}>Editar</button>
                      <button className="link-button danger" onClick={() => deleteRecord(record.id)}>Eliminar</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modal && (
        <DeclaracionModal
          token={token}
          user={user}
          record={modal.record}
          mode={modal.type}
          onClose={() => setModal(null)}
          onSaved={() => { setModal(null); load() }}
        />
      )}
    </>
  )
}

function DeclaracionModal({ token, user, record, mode, onClose, onSaved }) {
  const esAdmin = user.rol === 'ADMIN'
  const [form, setForm] = useState({
    emisor: record?.emisor || '',
    anio: record?.anio ?? new Date().getFullYear() - 1,
    usuario_id: record?.usuario ?? '',
  })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      const body = {
        emisor: form.emisor,
        anio: Number(form.anio),
      }

      const cambiaUsuario = esAdmin
        && form.usuario_id
        && (mode === 'create' || String(form.usuario_id) !== String(record?.usuario ?? ''))

      if (cambiaUsuario) {
        body.usuario_id = Number(form.usuario_id)
      }

      const path = mode === 'edit'
        ? `/declaraciones/${record.id}/`
        : '/declaraciones/'

      await apiFetch(path, {
        method: mode === 'edit' ? 'PUT' : 'POST',
        body: JSON.stringify(body),
      }, token)
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title={mode === 'edit' ? 'Editar declaración jurada' : 'Nueva declaración jurada'} onClose={onClose}>
      <form className="form-stack" onSubmit={submit}>
        <label>
          Emisor
          <input value={form.emisor} onChange={(e) => setForm({ ...form, emisor: e.target.value })} required />
        </label>
        {esAdmin && (
          <UsuarioSelect
            token={token}
            value={form.usuario_id}
            onChange={(value) => setForm({ ...form, usuario_id: value })}
            label="Asignar a corredor"
          />
        )}
        <label>
          Año
          <input type="number" value={form.anio} onChange={(e) => setForm({ ...form, anio: e.target.value })} required />
        </label>
        {error && <div className="form-error">{error}</div>}
        <div className="modal-actions">
          <button type="button" className="button secondary" onClick={onClose}>Cancelar</button>
          <button className="button primary" disabled={saving}>{saving ? 'Guardando...' : 'Guardar'}</button>
        </div>
      </form>
    </Modal>
  )
}

function Usuarios({ token, user: currentUser }) {
  const [users, setUsers] = useState([])
  const [modal, setModal] = useState(null)
  const [message, setMessage] = useState('')

  async function load() {
    try {
      const data = await apiFetch('/usuarios/', {}, token)
      setUsers(Array.isArray(data) ? data : data.results || [])
    } catch (err) {
      setMessage(err.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function deleteUser(item) {
    if (!window.confirm(`¿Eliminar al usuario ${item.nombre_usuario}?`)) return

    try {
      await apiFetch(`/usuarios/${item.id}/`, { method: 'DELETE' }, token)
      await load()
    } catch (err) {
      setMessage(err.message)
    }
  }

  return (
    <>
      <PageHeader
        title="Usuarios"
        description="Administra los usuarios que tienen acceso al mantenedor."
        action={<button className="button primary" onClick={() => setModal({ type: 'create' })}>+ Nuevo usuario</button>}
      />

      {message && <div className="inline-message">{message}</div>}

      <section className="panel table-panel">
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Nombre</th>
                <th>Usuario</th>
                <th>Rol</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {users.map((item) => (
                <tr key={item.id}>
                  <td>{item.id}</td>
                  <td>{item.nombre}</td>
                  <td>{item.nombre_usuario}</td>
                  <td><span className="badge">{item.rol}</span></td>
                  <td className="actions-cell">
                    <button className="link-button" onClick={() => setModal({ type: 'edit', record: item })}>Editar</button>
                    {item.id !== currentUser.id && (
                      <button className="link-button danger" onClick={() => deleteUser(item)}>Eliminar</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {modal && (
        <UsuarioModal
          token={token}
          record={modal.record}
          mode={modal.type}
          onClose={() => setModal(null)}
          onSaved={() => { setModal(null); load() }}
        />
      )}
    </>
  )
}

function UsuarioModal({ token, record, mode, onClose, onSaved }) {
  const esEdicion = mode === 'edit'
  const [form, setForm] = useState({
    nombre: record?.nombre || '',
    nombre_usuario: record?.nombre_usuario || '',
    contrasenia: '',
    rol: record?.rol || 'CORREDOR',
  })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      const body = {
        nombre: form.nombre,
        nombre_usuario: form.nombre_usuario,
        rol: form.rol,
      }

      if (!esEdicion) {
        body.contrasenia = form.contrasenia
      }

      await apiFetch(esEdicion ? `/usuarios/${record.id}/` : '/usuarios/', {
        method: esEdicion ? 'PUT' : 'POST',
        body: JSON.stringify(body),
      }, token)
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title={esEdicion ? 'Editar usuario' : 'Nuevo usuario'} onClose={onClose}>
      <form className="form-stack" onSubmit={submit}>
        <label>
          Nombre
          <input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} required />
        </label>
        <label>
          Usuario
          <input value={form.nombre_usuario} onChange={(e) => setForm({ ...form, nombre_usuario: e.target.value })} required />
        </label>
        {!esEdicion && (
          <label>
            Contraseña
            <input
              type="password"
              minLength={6}
              value={form.contrasenia}
              onChange={(e) => setForm({ ...form, contrasenia: e.target.value })}
              required
            />
          </label>
        )}
        {esEdicion && (
          <p className="info-text">La contraseña no se puede modificar desde aquí.</p>
        )}
        <label>
          Rol
          <select value={form.rol} onChange={(e) => setForm({ ...form, rol: e.target.value })}>
            <option value="CORREDOR">Corredor</option>
            <option value="ADMIN">Administrador</option>
          </select>
        </label>
        {error && <div className="form-error">{error}</div>}
        <div className="modal-actions">
          <button type="button" className="button secondary" onClick={onClose}>Cancelar</button>
          <button className="button primary" disabled={saving}>{saving ? 'Guardando...' : (esEdicion ? 'Guardar cambios' : 'Crear usuario')}</button>
        </div>
      </form>
    </Modal>
  )
}

function Auditoria({ token }) {
  const [records, setRecords] = useState([])
  const [filters, setFilters] = useState({ accion: '', entidad: '', usuario: '', exitoso: '' })
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')

  async function load(custom = filters) {
    setLoading(true)
    setMessage('')

    try {
      const params = new URLSearchParams()
      if (custom.accion) params.set('accion', custom.accion)
      if (custom.entidad) params.set('entidad', custom.entidad)
      if (custom.usuario) params.set('usuario', custom.usuario)
      if (custom.exitoso) params.set('exitoso', custom.exitoso)
      const query = params.toString() ? `?${params.toString()}` : ''
      const data = await apiFetch(`/auditoria/${query}`, {}, token)
      setRecords(Array.isArray(data) ? data : data.results || [])
    } catch (err) {
      setMessage(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <>
      <PageHeader
        title="Auditoría"
        description="Registro de operaciones realizadas en el sistema."
      />

      <section className="panel filter-panel">
        <div className="filter-grid audit-filter">
          <label>
            Acción
            <select value={filters.accion} onChange={(e) => setFilters({ ...filters, accion: e.target.value })}>
              <option value="">Todas</option>
              <option value="LOGIN">Login</option>
              <option value="LOGIN_FALLIDO">Login fallido</option>
              <option value="LOGOUT">Logout</option>
              <option value="CREAR">Crear</option>
              <option value="ACTUALIZAR">Actualizar</option>
              <option value="ELIMINAR">Eliminar</option>
              <option value="IMPORTAR">Importar</option>
              <option value="ACCESO_DENEGADO">Acceso denegado</option>
            </select>
          </label>
          <label>
            Entidad
            <input value={filters.entidad} onChange={(e) => setFilters({ ...filters, entidad: e.target.value })} placeholder="Usuario, Calificacion..." />
          </label>
          <label>
            ID usuario
            <input type="number" value={filters.usuario} onChange={(e) => setFilters({ ...filters, usuario: e.target.value })} placeholder="1" />
          </label>
          <label>
            Resultado
            <select value={filters.exitoso} onChange={(e) => setFilters({ ...filters, exitoso: e.target.value })}>
              <option value="">Todos</option>
              <option value="true">Exitoso</option>
              <option value="false">Fallido</option>
            </select>
          </label>
          <div className="filter-actions">
            <button className="button primary" onClick={() => load()}>Buscar</button>
            <button className="button secondary" onClick={() => { const empty = { accion: '', entidad: '', usuario: '', exitoso: '' }; setFilters(empty); load(empty) }}>Limpiar</button>
          </div>
        </div>
      </section>

      {message && <div className="inline-message">{message}</div>}

      <section className="panel table-panel">
        <div className="panel-title-row">
          <div>
            <h2>Registros</h2>
            <span>{records.length} registro(s)</span>
          </div>
        </div>

        {loading ? <div className="empty-state">Cargando auditoría...</div> : records.length === 0 ? <div className="empty-state">No hay registros de auditoría.</div> : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Usuario</th>
                  <th>Acción</th>
                  <th>Entidad</th>
                  <th>ID</th>
                  <th>IP</th>
                  <th>Resultado</th>
                  <th>Detalle</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>{new Date(record.fecha).toLocaleString('es-CL')}</td>
                    <td>{record.usuario_nombre || record.nombre_usuario_intento || '-'}</td>
                    <td><span className="badge">{record.accion}</span></td>
                    <td>{record.entidad || '-'}</td>
                    <td>{record.entidad_id || '-'}</td>
                    <td>{record.ip || '-'}</td>
                    <td>{record.exitoso ? 'Sí' : 'No'}</td>
                    <td><code>{JSON.stringify(record.detalle)}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

function PageHeader({ title, description, action }) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </div>
  )
}

function Modal({ title, children, onClose }) {
  return (
    <div className="modal-backdrop" onMouseDown={onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{title}</h2>
          <button className="close-button" onClick={onClose}>×</button>
        </div>
        {children}
      </div>
    </div>
  )
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)

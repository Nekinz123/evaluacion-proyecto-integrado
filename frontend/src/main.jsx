import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './styles.css'

const API_URL = `${import.meta.env.VITE_API_URL}/api`;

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
    const message = data?.error || data?.detail || 'Ocurrió un error en la solicitud.'
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message))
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
  const [loading, setLoading] = useState(false)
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
  }, [])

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
        </aside>

        <main className="content">
          {page === 'calificaciones' && (
            <Calificaciones token={token} user={user} setError={setError} />
          )}
          {page === 'carga' && (
            <CargaMasiva token={token} user={user} />
          )}
          {page === 'declaraciones' && (
            <Declaraciones token={token} />
          )}
          {page === 'usuarios' && user.rol === 'ADMIN' && (
            <Usuarios token={token} />
          )}
        </main>
      </div>

      {loading && <div className="loading-overlay">Cargando...</div>}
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
  const [nombre_usuario, setNombreUsuario] = useState('')
  const [contrasenia, setContrasenia] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      const data = await apiFetch('/login/', {
        method: 'POST',
        body: JSON.stringify({ nombre_usuario, contrasenia }),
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
        <h1>NUAM</h1>
        <p className="login-subtitle">Mantenedor de calificaciones tributarias</p>

        <form onSubmit={submit} className="form-stack">
          <label>
            Usuario
            <input
              value={nombre_usuario}
              onChange={(e) => setNombreUsuario(e.target.value)}
              placeholder="Ingresa tu usuario"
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
              required
            />
          </label>

          <button className="button primary full" disabled={loading}>
            {loading ? 'Ingresando...' : 'Ingresar'}
          </button>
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
          ? 'Consulta y administra las calificaciones registradas.'
          : 'Ingresa y mantiene tus calificaciones tributarias.'}
        action={user.rol === 'CORREDOR' && (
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
                    {user.rol === 'ADMIN' && <td>{record.usuario}</td>}
                    <td>{record.emisor}</td>
                    <td>{record.anio}</td>
                    <td><span className="badge">{record.criterio}</span></td>
                    <td>{record.valor}</td>
                    <td className="actions-cell">
                      {user.rol === 'CORREDOR' && (
                        <>
                          <button className="link-button" onClick={() => setModal({ type: 'edit', record })}>Editar</button>
                          <button className="link-button danger" onClick={() => deleteRecord(record.id)}>Eliminar</button>
                        </>
                      )}
                      {user.rol === 'ADMIN' && (
                        <button className="link-button" onClick={() => setModal({ type: 'edit', record })}>Editar</button>
                      )}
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

function CalificacionModal({ token, record, mode, onClose, onSaved }) {
  const [form, setForm] = useState({
    codigo: record?.codigo || '',
    emisor: record?.emisor || '',
    anio: record?.anio || new Date().getFullYear(),
    criterio: record?.criterio || 'MONTO',
    valor: record?.valor || '',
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
        ...form,
        anio: Number(form.anio),
        valor: form.valor,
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

function CargaMasiva({ token, user }) {
  const [file, setFile] = useState(null)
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

    try {
      const data = await apiFetch('/carga/', {
        method: 'POST',
        body: formData,
      }, token)

      setResult(`${data.mensaje}. Registros procesados: ${data.registros}.`)
      setFile(null)
      event.target.reset()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (user.rol !== 'CORREDOR') {
    return (
      <>
        <PageHeader title="Carga masiva" description="Importación de calificaciones mediante archivo CSV." />
        <section className="panel empty-state">La carga masiva está disponible para corredores.</section>
      </>
    )
  }

  return (
    <>
      <PageHeader title="Carga masiva" description="Actualiza o agrega calificaciones mediante un archivo CSV." />

      <section className="panel upload-panel">
        <div className="upload-icon">↑</div>
        <h2>Importar archivo</h2>
        <p>Selecciona un CSV con las columnas: <strong>ID, Emisor, Año, Criterio, Valor</strong>.</p>

        <form onSubmit={upload}>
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
        <p>Si el ID ya pertenece a una calificación del corredor, sus datos se actualizan. Si no existe, se crea un nuevo registro.</p>
      </section>
    </>
  )
}

function Declaraciones({ token }) {
  const [records, setRecords] = useState([])
  const [filters, setFilters] = useState({ emisor: '', anio: '' })
  const [loading, setLoading] = useState(false)
  const [modal, setModal] = useState(false)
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

  return (
    <>
      <PageHeader
        title="Declaraciones juradas"
        description="Consulta declaraciones de años anteriores por emisor y año."
        action={<button className="button primary" onClick={() => setModal(true)}>+ Nueva declaración</button>}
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
                  <th>Emisor</th>
                  <th>Año</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>{record.id}</td>
                    <td>{record.emisor}</td>
                    <td>{record.anio}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modal && (
        <DeclaracionModal token={token} onClose={() => setModal(false)} onSaved={() => { setModal(false); load() }} />
      )}
    </>
  )
}

function DeclaracionModal({ token, onClose, onSaved }) {
  const [form, setForm] = useState({ emisor: '', anio: new Date().getFullYear() - 1 })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      await apiFetch('/declaraciones/', {
        method: 'POST',
        body: JSON.stringify({ ...form, anio: Number(form.anio) }),
      }, token)
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title="Nueva declaración jurada" onClose={onClose}>
      <form className="form-stack" onSubmit={submit}>
        <label>
          Emisor
          <input value={form.emisor} onChange={(e) => setForm({ ...form, emisor: e.target.value })} required />
        </label>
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

function Usuarios({ token }) {
  const [users, setUsers] = useState([])
  const [modal, setModal] = useState(false)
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

  return (
    <>
      <PageHeader
        title="Usuarios"
        description="Administra los usuarios que tienen acceso al mantenedor."
        action={<button className="button primary" onClick={() => setModal(true)}>+ Nuevo usuario</button>}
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
              </tr>
            </thead>
            <tbody>
              {users.map((item) => (
                <tr key={item.id}>
                  <td>{item.id}</td>
                  <td>{item.nombre}</td>
                  <td>{item.nombre_usuario}</td>
                  <td><span className="badge">{item.rol}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {modal && <UsuarioModal token={token} onClose={() => setModal(false)} onSaved={() => { setModal(false); load() }} />}
    </>
  )
}

function UsuarioModal({ token, onClose, onSaved }) {
  const [form, setForm] = useState({ nombre: '', nombre_usuario: '', contrasenia: '', rol: 'CORREDOR' })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      await apiFetch('/usuarios/', {
        method: 'POST',
        body: JSON.stringify(form),
      }, token)
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title="Nuevo usuario" onClose={onClose}>
      <form className="form-stack" onSubmit={submit}>
        <label>
          Nombre
          <input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} required />
        </label>
        <label>
          Usuario
          <input value={form.nombre_usuario} onChange={(e) => setForm({ ...form, nombre_usuario: e.target.value })} required />
        </label>
        <label>
          Contraseña
          <input type="password" value={form.contrasenia} onChange={(e) => setForm({ ...form, contrasenia: e.target.value })} required />
        </label>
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
          <button className="button primary" disabled={saving}>{saving ? 'Guardando...' : 'Crear usuario'}</button>
        </div>
      </form>
    </Modal>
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

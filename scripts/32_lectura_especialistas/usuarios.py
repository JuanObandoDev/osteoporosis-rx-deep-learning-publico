"""Usuarios de la lectura de especialistas. La clave se guarda cifrada; se muestra una sola vez, al crearla.

    .venv_gpu\\Scripts\\python.exe scripts/32_lectura_especialistas/usuarios.py crear nombre
    ... usuarios.py crear nombre --prueba     (sus respuestas no entran al analisis)
    ... usuarios.py clave nombre              (clave nueva)
    ... usuarios.py desactivar nombre
    ... usuarios.py listar
    ... usuarios.py admin-local               (admin / admin, de prueba y solo desde este PC)
"""
import os, re, secrets, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from app.backend.lectura import ahora, cifrar, conectar  # noqa: E402

LETRAS = "abcdefghjkmnpqrstuvwxyz23456789"       # sin caracteres que se confundan


def nueva():
    return "-".join("".join(secrets.choice(LETRAS) for _ in range(4)) for _ in range(4))


def main(a):
    accion, nombre = a[0], (a[1].strip().lower() if len(a) > 1 else "")
    with conectar() as c:
        if accion == "listar":
            for u in c.execute("""SELECT u.*, (SELECT COUNT(*) FROM respuestas r WHERE r.usuario_id=u.id) n,
                                  (SELECT COUNT(*) FROM tandas t WHERE t.usuario_id=u.id) t FROM usuarios u ORDER BY id"""):
                print(f"{u['usuario']:<20} respuestas {u['n']:>3}  tandas cerradas {u['t']:>2}" + "  [prueba]" * u["prueba"] + "  [solo este PC]" * u["solo_local"] + "  [desactivado]" * (not u["activo"]))
            return
        if accion == "admin-local":
            c.execute("INSERT OR IGNORE INTO usuarios(usuario,clave,prueba,solo_local,creado) VALUES('admin',?,1,1,?)", (cifrar("admin"), ahora()))
            print("Listo: admin / admin, solo desde este PC."); return
        assert re.fullmatch(r"[a-z0-9._-]{3,40}", nombre), "usuario: de 3 a 40 letras sin tilde, numeros, punto o guion"
        if accion == "desactivar":
            n = c.execute("UPDATE usuarios SET activo=0 WHERE usuario=?", (nombre,)).rowcount; print("Desactivado." if n else "No existe."); return
        k = nueva()
        if accion == "crear":
            assert nombre != "admin", "usa admin-local"
            c.execute("INSERT INTO usuarios(usuario,clave,prueba,creado) VALUES(?,?,?,?)", (nombre, cifrar(k), int("--prueba" in a), ahora()))
        elif accion == "clave":
            assert nombre != "admin", "la clave de admin no se cambia: es solo local"
            assert c.execute("UPDATE usuarios SET clave=? WHERE usuario=?", (cifrar(k), nombre)).rowcount, "no existe"
            c.execute("DELETE FROM sesiones WHERE usuario_id=(SELECT id FROM usuarios WHERE usuario=?)", (nombre,))
        else:
            raise SystemExit(__doc__)
    print(f"Usuario: {nombre}\nClave:   {k}\nGuardala ahora: no se vuelve a mostrar.")


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) > 1 else print(__doc__)

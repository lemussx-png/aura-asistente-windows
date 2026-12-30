# Aura — Asistente Animada de Escritorio para Windows

Una asistente femenina animada y elegante que camina o flota sobre tu escritorio de Windows para acompañarte durante el día:

- **📧 Lee tus correos en voz alta**: Se conecta por IMAP SSL a **Gmail, Outlook/Hotmail, Yahoo** u otros servidores, revisa correos nuevos sin marcarlos como leídos y te los lee con voz femenina en español.
- **📝 Cosas por recordar (Notas y Pendientes)**: Lista rápida de pendientes que Aura te recuerda y lee cuando se lo pides.
- **🔔 Recordatorios y avisos**: Recordatorios programados por hora/días, cuenta regresiva rápida y botón de **Posponer**.
- **💧 Pausas saludables y Resumen del día**: Te saluda según la hora, resume tus correos y pendientes, y te recuerda hidratarte o descansar la vista.
- **👗 4 estilos visuales y 4 modos de movimiento**: *Ejecutiva Chic*, *Casual Moderna*, *Cyber Elegante* y *Cálida Coral*; puede caminar, flotar, recorrer bordes o quedarse quieta.

---

## Instalación en Windows (1 clic)

1. Descomprime `AsistenteAnimada_Windows.zip`.
2. Haz doble clic en **`Instalar_en_Windows.bat`**.
3. Se instalará en `%LOCALAPPDATA%\AsistenteAnimadaAura` con accesos directos en **Escritorio** y **Menú Inicio**, ícono propio y opción de **iniciar automáticamente con Windows**.

### Configurar lectura de correos (Gmail / Outlook)
1. Haz **doble clic** o **clic derecho** sobre Aura → **Abrir Panel**.
2. En la pestaña **📧 Leer Correos (IMAP)** pulsa **Gmail** o **Outlook/Hotmail**.
3. Ingresa tu correo y una **Contraseña de aplicación** (en tu cuenta de Google/Microsoft > Seguridad > Contraseñas de aplicación).
4. Pulsa **Revisar y leer ahora**.

---

## Compilar ejecutable `.exe` independiente
- Ejecuta **`Compilar_EXE.bat`** en Windows para generar `dist\AuraAsistente.exe`.
- O compila **`installer\AsistenteAura_Setup.iss`** con Inno Setup para generar el instalador `AuraAsistente_Setup.exe`.

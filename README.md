# ym-recorte-grabaciones

Recorte automático de las grabaciones de las sesiones en vivo del Sistema YessMovement.

Deja en Vimeo solo la formación: desde que el ponente entra en el tema hasta que acaba, sin la espera ni la despedida.

## Cómo funciona

1. Descarga la grabación original de Vimeo.
2. La recorta con ffmpeg en el segundo exacto de inicio y de fin.
3. Según el modo:
   - **prueba**: la sube como vídeo nuevo, sin listar, para compararla. El original no se toca.
   - **aplicar**: la sube como nueva versión del mismo vídeo. El enlace no cambia y la versión anterior queda en el historial de Vimeo.

## Seguridad

- La llave de Vimeo vive solo en *Settings → Secrets → Actions → `VIMEO_TOKEN`*. Nunca va en el código ni en los registros.
- El repositorio no guarda vídeos ni datos de socios: solo el código del robot.

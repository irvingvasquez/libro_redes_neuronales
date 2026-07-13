# Introducción a las redes neuronales (edición web)

Libro HTML navegable (estilo [d2l.ai](https://d2l.ai/)): menú lateral, secciones y botones **Anterior / Siguiente**.

Autor: **[Juan Irving Vasquez](https://jivg.org)**  
Licencia: [CC BY-NC 4.0](LICENSE) (Creative Commons Atribución-NoComercial)  
Repositorio: [irvingvasquez/libro_redes_neuronales](https://github.com/irvingvasquez/libro_redes_neuronales)

## Leer en línea

**Libro publicado:** [https://irvingvasquez.github.io/libro_redes_neuronales/](https://irvingvasquez.github.io/libro_redes_neuronales/)

El sitio se genera automáticamente con GitHub Actions (Quarto → `_book/` → GitHub Pages) mediante [`.github/workflows/publish.yml`](.github/workflows/publish.yml).

### Activar Pages (solo la primera vez)

1. En el repo: **Settings → Pages**
2. *Build and deployment* → **Source: GitHub Actions**
3. Tras un push a `main`, revisa la pestaña **Actions** hasta que el workflow *Publish Quarto book* termine en verde

## Vista previa local

Requisitos: [Quarto](https://quarto.org/docs/get-started/) ≥ 1.4

```bash
quarto preview
```

Para generar el sitio estático en `_book/`:

```bash
quarto render
```

Luego abre `_book/index.html` en el navegador.

## Contenido incluido

1. Introducción  
2. Preliminares  
3. Redes neuronales fundamentales  
4. Aprendizaje  

## Estructura

| Ruta | Rol |
|------|-----|
| `_quarto.yml` | Configuración del libro Quarto |
| `chapters/<capitulo>/*.qmd` | Una página por sección |
| `images/` | Figuras para la web (PNG/JPG) |
| `scripts/` | Utilidades de mantenimiento del sitio |
| `_book/` | Salida HTML (generada; no versionar) |

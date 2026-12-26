import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'
export default defineConfig({
  base: './',
  plugins: [
    viteSingleFile(),
    {
      name: 'offline-policy',
      apply: 'build',
      transformIndexHtml(html) {
        return html.replace(
          '<head>',
          `<head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'none'; script-src 'unsafe-inline' blob: data:; worker-src blob: data:; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'">`,
        )
      },
    },
  ],
  build: { target: 'es2022', sourcemap: false },
})

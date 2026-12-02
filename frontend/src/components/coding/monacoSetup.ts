/// <reference types="vite/client" />
// Monaco is bundled locally (no CDN at runtime): the loader is pointed at the npm `monaco-editor`
// package and its web workers are emitted by Vite from the same package.
import { loader } from '@monaco-editor/react'
import * as monaco from 'monaco-editor'
import EditorWorker from 'monaco-editor/editor/editor.worker.js?worker'
import JsonWorker from 'monaco-editor/language/json/json.worker.js?worker'
import TsWorker from 'monaco-editor/language/typescript/ts.worker.js?worker'

declare global {
  interface Window {
    MonacoEnvironment?: { getWorker: (workerId: string, label: string) => Worker }
  }
}

let configured = false

export const EDITOR_THEME = 'interviewmind-dark'

export function setupMonaco() {
  if (configured) return
  configured = true
  window.MonacoEnvironment = {
    getWorker(_workerId: string, label: string) {
      if (label === 'json') return new JsonWorker()
      if (label === 'typescript' || label === 'javascript') return new TsWorker()
      return new EditorWorker()
    },
  }
  loader.config({ monaco })
  // Colours follow the app's dark design tokens (index.css @theme).
  monaco.editor.defineTheme(EDITOR_THEME, {
    base: 'vs-dark',
    inherit: true,
    rules: [],
    colors: {
      'editor.background': '#0b1120',
      'editor.lineHighlightBackground': '#131c2e',
      'editorLineNumber.foreground': '#7f8ca3',
      'editorLineNumber.activeForeground': '#eef2f8',
      'editorGutter.background': '#0b1120',
    },
  })
}

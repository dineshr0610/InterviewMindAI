import { useEffect, useRef } from 'react'
import Editor, { type OnMount } from '@monaco-editor/react'
import { LoadingState } from '../ui/StateMessage'
import { EDITOR_THEME, setupMonaco } from './monacoSetup'

setupMonaco()

export interface CodeEditorProps {
  value: string
  onChange: (value: string) => void
  /** Monaco language id (from the backend's language list). */
  language: string
  readOnly?: boolean
  ariaLabel: string
  /** Receives a "format document" function when Monaco has a formatter for this language, otherwise null. */
  onFormatterChange?: (format: (() => void) | null) => void
}

type EditorInstance = Parameters<OnMount>[0]

/** Monaco editor bundled locally: line numbers, syntax highlighting and Format Document where supported. */
export default function CodeEditor({ value, onChange, language, readOnly, ariaLabel, onFormatterChange }: CodeEditorProps) {
  const editorRef = useRef<EditorInstance | null>(null)
  const formatterCb = useRef(onFormatterChange)
  formatterCb.current = onFormatterChange

  const publishFormatter = () => {
    const editor = editorRef.current
    const cb = formatterCb.current
    if (!cb) return
    if (!editor || readOnly) return cb(null)
    // Formatting providers register asynchronously; check after the model's language settles.
    window.setTimeout(() => {
      const action = editor.getAction('editor.action.formatDocument')
      cb(action && action.isSupported() ? () => void action.run() : null)
    }, 300)
  }

  useEffect(() => {
    publishFormatter()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language, readOnly])

  return (
    <div className="h-full min-h-[320px] w-full overflow-hidden rounded-lg border border-border">
      <Editor
        height="100%"
        language={language}
        value={value}
        theme={EDITOR_THEME}
        onChange={(v) => onChange(v ?? '')}
        onMount={(editor) => {
          editorRef.current = editor
          publishFormatter()
        }}
        loading={<LoadingState compact title="Loading editor..." />}
        options={{
          readOnly,
          ariaLabel,
          lineNumbers: 'on',
          minimap: { enabled: false },
          fontSize: 14,
          tabSize: 4,
          automaticLayout: true,
          scrollBeyondLastLine: false,
          wordWrap: 'off',
          renderLineHighlight: 'line',
          tabFocusMode: false,
        }}
      />
    </div>
  )
}

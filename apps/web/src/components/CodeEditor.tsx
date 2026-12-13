"use client";
import Editor, { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";
import { useCallback, useRef } from "react";

self.MonacoEnvironment = {
  getWorker: () => new Worker("/monaco/editor.worker.js"),
};
loader.config({ monaco });

export default function CodeEditor({
  value,
  language,
  onChange,
  onRun,
  onSubmit,
}: {
  value: string;
  language: string;
  onChange: (s: string) => void;
  onRun: () => void;
  onSubmit: () => void;
}) {
  const runRef = useRef(onRun);
  runRef.current = onRun;
  const submitRef = useRef(onSubmit);
  submitRef.current = onSubmit;
  const changeRef = useRef(onChange);
  changeRef.current = onChange;
  const handleChange = useCallback(
    (v: string | undefined) => changeRef.current(v || ""),
    [],
  );
  return (
    <Editor
      height="100%"
      theme="vs-dark"
      language={language}
      value={value}
      onChange={handleChange}
      loading={<div className="loading">Loading editor…</div>}
      onMount={(editor, monaco) => {
        editor.addCommand(
          monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter,
          () => runRef.current(),
        );
        editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () =>
          submitRef.current(),
        );
      }}
      options={{
        ariaLabel: "Code editor",
        fontSize: 14,
        fontFamily: 'Consolas, "Liberation Mono", monospace',
        minimap: { enabled: false },
        padding: { top: 20 },
        scrollBeyondLastLine: false,
        automaticLayout: true,
        tabSize: 4,
        wordWrap: "on",
        lineNumbersMinChars: 3,
        renderLineHighlight: "line",
        overviewRulerLanes: 0,
        accessibilitySupport: "on",
      }}
    />
  );
}

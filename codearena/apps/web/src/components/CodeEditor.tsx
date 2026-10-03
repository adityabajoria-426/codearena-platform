"use client";
import Editor, { loader } from "@monaco-editor/react";
import { useCallback, useRef } from "react";
loader.config({ paths: { vs: "/monaco/vs" } });

export default function CodeEditor({
  value,
  language,
  onChange,
  onSubmit,
}: {
  value: string;
  language: string;
  onChange: (s: string) => void;
  onSubmit: () => void;
}) {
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
      language={language === "cpp" ? "cpp" : language}
      value={value}
      onChange={handleChange}
      loading={<div className="loading">Loading editor…</div>}
      onMount={(editor, monaco) => {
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

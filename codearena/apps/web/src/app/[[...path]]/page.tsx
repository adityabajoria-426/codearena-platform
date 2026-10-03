import { Suspense } from "react";
import Arena from "@/components/Arena";

export default function Page() {
  return (
    <Suspense fallback={<div className="boot">Loading Code Arena…</div>}>
      <Arena />
    </Suspense>
  );
}

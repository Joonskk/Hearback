"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { finishResumeUpload, startResumeUpload } from "@/app/resumes/actions";
import {
  checkResumeFile,
  checkResumeName,
  nameFromFilename,
} from "@/lib/resumes";

// What the uploader is doing right now; drives the status text.
type Step = "idle" | "uploading" | "reading";

const inputClass = "rounded border px-3 py-2";

export function ResumeUploader({ existingNames }: { existingNames: string[] }) {
  const router = useRouter();
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [step, setStep] = useState<Step>("idle");
  const [error, setError] = useState<string | null>(null);

  async function upload(file: File, name: string, form: HTMLFormElement) {
    // 1. Ask our server for a presigned upload URL.
    setStep("uploading");
    const start = await startResumeUpload(name, file.name, file.size);
    if (!start.ok) {
      setError(start.message);
      setStep("idle");
      return;
    }

    // 2. Send the file straight from the browser to S3. The URL itself is the
    //    permission, so there's no login header. Content-Type must match what was signed.
    try {
      const response = await fetch(start.data.upload_url, {
        method: "PUT",
        headers: { "Content-Type": "application/pdf" },
        body: file,
      });
      if (!response.ok) {
        throw new Error(`S3 answered ${response.status}`);
      }
    } catch {
      setError("The upload failed. Check your connection and try again.");
      setStep("idle");
      return;
    }

    // 3. Tell our server the file is there; it reads and parses it.
    setStep("reading");
    const finish = await finishResumeUpload(start.data.resume_id);
    setStep("idle");
    if (!finish.ok) {
      setError(finish.message);
      return;
    }
    // Empty the form for the next upload (form.reset() clears the file input).
    form.reset();
    setName("");
    setFile(null);
    // Show the resume you just uploaded. If parsing failed, its parse_error shows
    // right under this form.
    router.push(`/resumes?id=${start.data.resume_id}`);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // Stop the browser's normal form submit (a full page load); we upload ourselves.
    event.preventDefault();
    if (file === null) {
      setError("Choose a PDF file.");
      return;
    }
    // A wrong file or name fails here, before anything is uploaded.
    const problem =
      checkResumeFile(file) ?? checkResumeName(name, existingNames);
    if (problem !== null) {
      setError(problem);
      return;
    }
    setError(null);
    upload(file, name.trim(), event.currentTarget);
  }

  const isBusy = step !== "idle";

  return (
    <form
      onSubmit={handleSubmit}
      className="flex flex-col gap-3 rounded border p-4"
    >
      <h2 className="font-medium">Upload a resume (PDF, up to 5 MB)</h2>

      <label className="flex flex-col gap-1 text-sm">
        File
        <input
          type="file"
          accept="application/pdf,.pdf"
          disabled={isBusy}
          onChange={(event) => {
            const chosen = event.target.files?.[0] ?? null;
            setFile(chosen);
            // Suggest a name from the file, unless the user already typed one.
            if (chosen !== null && name === "") {
              setName(nameFromFilename(chosen.name));
            }
          }}
          className="file:mr-3 file:rounded-full file:border file:bg-white file:px-3 file:py-1"
        />
      </label>

      <label className="flex flex-col gap-1 text-sm">
        Name (shown when you pick a resume, e.g. &quot;SWE resume&quot;)
        <input
          value={name}
          onChange={(event) => setName(event.target.value)}
          maxLength={100}
          disabled={isBusy}
          className={inputClass}
        />
      </label>

      <button
        type="submit"
        disabled={isBusy}
        className="self-start rounded-full bg-black px-4 py-2 text-white disabled:opacity-50"
      >
        {step === "idle" && "Upload"}
        {step === "uploading" && "Uploading…"}
        {step === "reading" && "Reading your resume…"}
      </button>

      {step === "reading" && (
        <p className="text-sm text-zinc-600">This takes a few seconds.</p>
      )}
      {error !== null && (
        <p className="rounded bg-red-50 p-3 text-sm text-red-800">{error}</p>
      )}
    </form>
  );
}

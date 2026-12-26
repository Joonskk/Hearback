"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { finishResumeUpload, startResumeUpload } from "@/app/resumes/actions";
import { ErrorBox } from "@/components/error-box";
import { Field } from "@/components/field";
import { field, primaryButton } from "@/components/styles";
import {
  checkResumeFile,
  checkResumeName,
  MAX_RESUME_NAME_LENGTH,
  nameFromFilename,
} from "@/lib/resumes";

// What the uploader is doing right now; drives the status text.
type Step = "idle" | "uploading" | "reading";

export function ResumeUploader({ existingNames }: { existingNames: string[] }) {
  const router = useRouter();
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [step, setStep] = useState<Step>("idle");
  const [error, setError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  /** Called for a picked file and a dropped one. Undefined means the picker was canceled. */
  function chooseFile(chosen: File | undefined) {
    if (chosen === undefined) {
      return;
    }
    const problem = checkResumeFile(chosen);
    setError(problem);
    if (problem !== null) {
      setFile(null);
      return;
    }
    setFile(chosen);
    // Suggest a name from the file, unless the user already typed their own.
    const suggested = file === null ? "" : nameFromFilename(file.name);
    if (name === "" || name === suggested) {
      setName(nameFromFilename(chosen.name));
    }
  }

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
    // Show the resume you just uploaded, with its parse_error if parsing failed.
    router.push(`/resumes?id=${start.data.resume_id}`);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // Stop the browser's normal form submit (a full page load); we upload ourselves.
    event.preventDefault();
    if (file === null) {
      setError("Choose a PDF file.");
      return;
    }
    // A wrong name fails here, before anything is uploaded.
    const problem = checkResumeName(name, existingNames);
    if (problem !== null) {
      setError(problem);
      return;
    }
    setError(null);
    upload(file, name.trim(), event.currentTarget);
  }

  const isBusy = step !== "idle";

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      {/* The whole area is the file input's label, so clicking it opens the file picker. */}
      <label
        onDragOver={(event) => {
          // Without this, the browser would open a dropped PDF instead.
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setIsDragging(false);
          if (!isBusy) {
            chooseFile(event.dataTransfer.files[0]);
          }
        }}
        className={`flex cursor-pointer flex-col items-center gap-1 rounded-2xl border-2 border-dashed p-6 text-center has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-brand ${
          isDragging ? "border-brand bg-soft" : "bg-panel hover:border-muted"
        }`}
      >
        <input
          type="file"
          accept="application/pdf,.pdf"
          disabled={isBusy}
          onChange={(event) => chooseFile(event.target.files?.[0])}
          className="sr-only"
        />
        <span className="max-w-full font-medium wrap-break-word">
          {file === null ? "Drop a PDF here" : file.name}
        </span>
        <span className="text-sm text-muted">
          {file === null
            ? "or choose a file, up to 5 MB"
            : "Choose a different file"}
        </span>
      </label>

      {file !== null && (
        <>
          <Field label="Name" hint="For example, SWE resume">
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              maxLength={MAX_RESUME_NAME_LENGTH}
              disabled={isBusy}
              className={field}
            />
          </Field>
          <button type="submit" disabled={isBusy} className={primaryButton}>
            {step === "idle" && "Upload"}
            {step === "uploading" && "Uploading…"}
            {step === "reading" && "Reading your resume…"}
          </button>
        </>
      )}
      {step === "reading" && (
        <p role="status" className="text-sm text-muted">
          This takes a few seconds.
        </p>
      )}
      <ErrorBox message={error} />
    </form>
  );
}

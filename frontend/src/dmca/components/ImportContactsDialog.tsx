import * as Dialog from "@radix-ui/react-dialog"
import { useQuery } from "@tanstack/react-query"
import { Upload, X } from "lucide-react"
import { type ReactNode, useState } from "react"
import { toast } from "sonner"
import { errorMessage } from "@/dmca/errors"
import type {
  CheckedDomainRow,
  CheckedEmailRow,
  ImportRowStatus,
  ImportSkips,
} from "@/dmca/types"
import { btnPrimary, btnSecondary, cardClass } from "@/dmca/ui"
import {
  importPreviewQueryOptions,
  useRunImport,
} from "@/queries/dmca/config.query"

const NO_SKIPS: ImportSkips = { emails: [], domains: [] }

type Tab = keyof ImportSkips

/** Config: add organizations, emails and site links from a .xlsx file. Shows
 * what will happen to every row first; rows can be unticked to leave them out. */
export function ImportContactsDialog({ trigger }: { trigger: ReactNode }) {
  const [open, setOpen] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  // bumped for every file picked, so each gets its own preview
  const [fileKey, setFileKey] = useState(0)
  const [skips, setSkips] = useState<ImportSkips>(NO_SKIPS)

  const preview = useQuery(importPreviewQueryOptions(file, fileKey, skips))
  const runImport = useRunImport()

  const reset = () => {
    setFile(null)
    setSkips(NO_SKIPS)
  }

  const pickFile = (picked: File | undefined) => {
    if (!picked) return
    setFile(picked)
    setFileKey((k) => k + 1)
    setSkips(NO_SKIPS)
  }

  // tick or untick a row; the preview is fetched again with the new skips
  const toggle = (tab: Tab, row: number) =>
    setSkips((current) => ({
      ...current,
      [tab]: current[tab].includes(row)
        ? current[tab].filter((r) => r !== row)
        : [...current[tab], row],
    }))

  const data = preview.data
  const toAdd = data
    ? [...data.emails, ...data.domains].filter((r) => r.status === "new").length
    : 0

  const onImport = () => {
    if (!file) return
    runImport.mutate(
      { file, skips },
      {
        onSuccess: (result) => {
          toast.success(
            `Imported ${result.organizations_created} organizations, ` +
              `${result.emails_added} emails, ${result.domains_created} sites ` +
              `and ${result.links_added} site links`,
          )
          setOpen(false)
          reset()
        },
      },
    )
  }

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        setOpen(next)
        if (!next) reset()
      }}
    >
      <Dialog.Trigger asChild>{trigger}</Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/30" />
        <Dialog.Content className="fixed left-1/2 top-1/2 flex max-h-[90vh] w-full max-w-5xl -translate-x-1/2 -translate-y-1/2 flex-col rounded-lg bg-white shadow-xl">
          <div className="flex items-start justify-between border-b border-slate-200 p-6">
            <div>
              <Dialog.Title className="text-lg font-semibold text-slate-900">
                Import from a spreadsheet
              </Dialog.Title>
              <Dialog.Description className="mt-1 text-sm text-slate-600">
                Adds organizations, their emails and site links. Nothing already
                in Config is changed or removed.
              </Dialog.Description>
            </div>
            <Dialog.Close
              className="text-slate-400 hover:text-slate-700"
              aria-label="Close"
            >
              <X className="size-5" />
            </Dialog.Close>
          </div>

          <div className="flex-1 space-y-6 overflow-y-auto p-6">
            {!file ? (
              <FilePicker onPick={pickFile} />
            ) : (
              <>
                <div className="flex items-center justify-between gap-3 text-sm">
                  <p className="text-slate-700">
                    <span className="font-medium">{file.name}</span>
                    {preview.isFetching && (
                      <span className="ml-2 text-slate-400">Checking…</span>
                    )}
                  </p>
                  <button
                    type="button"
                    onClick={reset}
                    className={btnSecondary}
                  >
                    Choose another file
                  </button>
                </div>

                {preview.isError && (
                  <p className="rounded-md bg-rose-50 p-3 text-sm text-rose-800">
                    {errorMessage(preview.error)}
                  </p>
                )}

                {data && (
                  <>
                    <RowsTable
                      title="Emails"
                      rows={data.emails}
                      onToggle={(row) => toggle("emails", row)}
                      columns={["Organization", "Email", "Type"]}
                      cells={(r: CheckedEmailRow) => [
                        <OrganizationCell key="org" row={r} />,
                        r.email,
                        r.type,
                      ]}
                      newLabel={(r: CheckedEmailRow) =>
                        r.organization_exists
                          ? "Existing organization · new email"
                          : "New organization · new email"
                      }
                    />
                    <RowsTable
                      title="Domains"
                      rows={data.domains}
                      onToggle={(row) => toggle("domains", row)}
                      columns={["Site", "Role", "Organization"]}
                      cells={(r: CheckedDomainRow) => [
                        r.domain,
                        r.role,
                        <OrganizationCell key="org" row={r} />,
                      ]}
                      newLabel={(r: CheckedDomainRow) =>
                        r.domain_exists
                          ? "Existing site · new link"
                          : "New site · new link"
                      }
                    />
                  </>
                )}
              </>
            )}
          </div>

          <div className="flex items-center justify-end gap-3 border-t border-slate-200 p-4">
            {data && (
              <p className="mr-auto text-xs text-slate-500">
                Only ticked rows are added. "(new)" means the organization isn't
                in Config yet; it's created only by a ticked Emails row.
              </p>
            )}
            <Dialog.Close asChild>
              <button type="button" className={btnSecondary}>
                Cancel
              </button>
            </Dialog.Close>
            <button
              type="button"
              onClick={onImport}
              // also wait for a re-check, so what's saved is what's shown
              disabled={
                !data ||
                toAdd === 0 ||
                preview.isFetching ||
                runImport.isPending
              }
              className={btnPrimary}
            >
              {runImport.isPending
                ? "Importing…"
                : `Import ${toAdd} row${toAdd === 1 ? "" : "s"}`}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

/** Picking the file, with what it should look like. */
function FilePicker({ onPick }: { onPick: (file: File | undefined) => void }) {
  return (
    <div className="space-y-4">
      <label
        className={`${cardClass} flex cursor-pointer flex-col items-center gap-2 border-dashed p-8 text-sm text-slate-600 hover:bg-slate-50`}
      >
        <Upload className="size-6 text-slate-400" />
        <span>Choose a .xlsx file</span>
        <input
          type="file"
          accept=".xlsx"
          className="sr-only"
          onChange={(e) => onPick(e.target.files?.[0])}
        />
      </label>
      <div className="text-sm text-slate-600">
        <p className="font-medium text-slate-700">The file needs two tabs:</p>
        <ul className="mt-1 list-disc space-y-1 pl-5">
          <li>
            <span className="font-medium">Emails</span>: organization, email,
            type (dmca, abuse, csam or general). One row per email; a new
            organization is created with its first email.
          </li>
          <li>
            <span className="font-medium">Domains</span>: domain, role
            (website_owner, cdn, host or registrar), organization. One row per
            link; the organization must already be in Config or in the Emails
            tab.
          </li>
        </ul>
        <p className="mt-1">
          The first row of each tab holds the column names. Other tabs are
          ignored.
        </p>
        <p className="mt-1">
          Tab and column names aren't case-sensitive ("Emails" and "emails" both
          work), but they must be spelled exactly as above.
        </p>
        <p className="mt-2 rounded-md bg-amber-50 p-2 font-medium text-amber-900">
          Note: Both tabs (Emails and Domains), with the correct columns, are
          required for a successful import. To import only emails or only
          domains, keep both tabs and leave the one you don't need with just its
          column names.
        </p>
      </div>
    </div>
  )
}

/** The organization's name, marked "(new)" when it isn't in Config yet. It's
 * only created through a ticked Emails row (see the note by the Import button). */
function OrganizationCell({
  row,
}: {
  row: { organization: string; organization_exists: boolean }
}) {
  return (
    <>
      {row.organization}
      {!row.organization_exists && row.organization && (
        <span className="ml-1 text-xs text-emerald-700">(new)</span>
      )}
    </>
  )
}

const STATUS_STYLE: Record<ImportRowStatus, string> = {
  new: "bg-emerald-100 text-emerald-800",
  exists: "bg-slate-100 text-slate-600",
  error: "bg-rose-100 text-rose-800",
  skipped: "bg-slate-100 text-slate-500",
}

type Row = {
  row: number
  status: ImportRowStatus
  message: string | null
}

/** One tab's rows: a tick box on the rows that can be added, what happens to
 * each, and why. */
function RowsTable<T extends Row>({
  title,
  rows,
  columns,
  cells,
  newLabel,
  onToggle,
}: {
  title: string
  rows: T[]
  columns: string[]
  cells: (row: T) => ReactNode[]
  newLabel: (row: T) => string
  onToggle: (row: number) => void
}) {
  const count = (status: ImportRowStatus) =>
    rows.filter((r) => r.status === status).length
  const label = (r: T) =>
    r.status === "new"
      ? newLabel(r)
      : r.status === "exists"
        ? (r.message ?? "Already in Config")
        : r.status === "error"
          ? "Error"
          : "Skipped"

  return (
    <section>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
        <p className="text-xs text-slate-500">
          {count("new")} to add · {count("exists")} already there ·{" "}
          {count("error")} with errors (left out) · {count("skipped")} unticked
        </p>
      </div>
      {rows.length === 0 ? (
        <p className="text-sm text-slate-500">No rows.</p>
      ) : (
        <div className={`${cardClass} overflow-x-auto`}>
          <table className="w-full text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs">
              <tr>
                <th className="w-8 px-3 py-2" aria-label="Include" />
                <th className="px-3 py-2 text-left font-medium text-slate-500">
                  Row
                </th>
                {columns.map((c) => (
                  <th
                    key={c}
                    className="px-3 py-2 text-left font-medium text-slate-500"
                  >
                    {c}
                  </th>
                ))}
                <th className="px-3 py-2 text-left font-medium text-slate-500">
                  What happens
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => {
                // only rows that add something can be ticked or unticked
                const tickable = r.status === "new" || r.status === "skipped"
                return (
                  <tr
                    key={r.row}
                    className={r.status === "new" ? "" : "text-slate-500"}
                  >
                    <td className="px-3 py-2">
                      {tickable && (
                        <input
                          type="checkbox"
                          checked={r.status === "new"}
                          onChange={() => onToggle(r.row)}
                          aria-label={`Include row ${r.row}`}
                        />
                      )}
                    </td>
                    <td className="px-3 py-2 text-slate-400">{r.row}</td>
                    {cells(r).map((cell, i) => (
                      <td key={i} className="px-3 py-2">
                        {cell}
                      </td>
                    ))}
                    <td className="px-3 py-2">
                      <span
                        className={`rounded px-1.5 py-0.5 text-xs font-medium ${STATUS_STYLE[r.status]}`}
                      >
                        {label(r)}
                      </span>
                      {/* the error's reason, or extra info on a new row */}
                      {r.message && r.status !== "exists" && (
                        <p
                          className={`mt-1 text-xs ${
                            r.status === "error"
                              ? "text-rose-700"
                              : "text-amber-700"
                          }`}
                        >
                          {r.message}
                        </p>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

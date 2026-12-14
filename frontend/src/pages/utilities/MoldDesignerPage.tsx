import { useCallback, useEffect, useMemo, useState } from "react";
import { api, ApiError } from "../../lib/apiClient";
import { useFetch } from "../../lib/useFetch";
import { MOLD_INFO_LABELS } from "../../lib/types";
import type { MoldDesign, MoldField, MoldOptions, MoldPreview } from "../../lib/types";
import { Loading, EmptyState, ErrorState } from "../../components/States";

/**
 * Turn a place into a 3D-printable topographic piece and a casting mold.
 *
 * Two loops, matching the backend. **Preview** is cheap and writes nothing, so
 * it's what you sit in while adjusting settings. **Save** keeps the recipe —
 * the resolved area plus the full settings — and the STLs are regenerated when
 * you download them. That's why print quality is chosen at download time: one
 * saved design serves both a resin printer and an FDM one.
 */

type SettingValue = number | string | boolean;

function defaultsFrom(fields: MoldField[]): Record<string, SettingValue> {
  return Object.fromEntries(fields.map((f) => [f.name, f.default]));
}

/** Group the fields while keeping the server's order, which is deliberate. */
function groupFields(fields: MoldField[]): [string, MoldField[]][] {
  const groups: [string, MoldField[]][] = [];
  for (const field of fields) {
    const last = groups[groups.length - 1];
    if (last && last[0] === field.group) last[1].push(field);
    else groups.push([field.group, [field]]);
  }
  return groups;
}

export function MoldDesignerPage() {
  const options = useFetch(() => api.get<MoldOptions>("/mold-designer/options"), []);
  const designs = useFetch(() => api.get<MoldDesign[]>("/mold-designer/designs"), []);

  const [values, setValues] = useState<Record<string, SettingValue> | null>(null);
  const [place, setPlace] = useState("");
  const [miles, setMiles] = useState("25");
  const [name, setName] = useState("");

  const [preview, setPreview] = useState<MoldPreview | null>(null);
  const [previewing, setPreviewing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyDownload, setBusyDownload] = useState<string | null>(null);

  // Seed the form from the server's defaults once they arrive, rather than
  // duplicating the engine's numbers here.
  useEffect(() => {
    if (options.data && values === null) setValues(defaultsFrom(options.data.fields));
  }, [options.data, values]);

  // Until the first preview comes back the server hasn't told us which fields
  // are inert, so work it out from the two rules that only need local state.
  // The server's answer replaces this as soon as it arrives.
  const inert = useMemo<Record<string, string>>(() => {
    if (preview) return preview.inert_fields;
    if (!values) return {};
    const guess: Record<string, string> = {};
    if (values.style !== "stylized") {
      for (const f of ["smooth_mm", "coast_smooth_mm", "water_steps", "step_mm", "steps_follow", "min_feature_mm"]) {
        guess[f] = "Only applies to the stylized style.";
      }
    }
    if (values.style !== "realistic") guess.sea_exag = "Only applies to the realistic style.";
    if (values.style === "stylized" && values.fit_depth) {
      guess.land_exag = "No effect in the stylized style while depth fitting is on.";
    }
    if (!place.trim() || values.shape === "round") {
      guess.aspect = "Only applies to a place lookup, and not to round pieces.";
    }
    return guess;
  }, [preview, values, place]);

  const area = useCallback(() => {
    const trimmed = place.trim();
    if (!trimmed) return null;
    const width = Number(miles);
    if (!Number.isFinite(width) || width <= 0) return null;
    return { place: trimmed, miles: width };
  }, [place, miles]);

  async function runPreview() {
    const where = area();
    if (!where || !values) {
      setError("Enter a place and how many miles across.");
      return;
    }
    setPreviewing(true);
    setError(null);
    try {
      const result = await api.post<MoldPreview>("/mold-designer/preview", {
        ...where,
        settings: values,
      });
      setPreview(result);
      if (!name.trim()) setName(result.suggested_name);
    } catch (err) {
      setPreview(null);
      setError(err instanceof ApiError ? String(err.detail) : "Could not build a preview.");
    } finally {
      setPreviewing(false);
    }
  }

  async function save() {
    const where = area();
    if (!where || !values) {
      setError("Enter a place and how many miles across.");
      return;
    }
    if (!name.trim()) {
      setError("Give the design a name.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api.post<MoldDesign>("/mold-designer/designs", {
        ...where,
        name: name.trim(),
        settings: values,
      });
      designs.reload();
      setPreview(null);
      setName("");
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Could not save the design.");
    } finally {
      setSaving(false);
    }
  }

  /**
   * Download one STL.
   *
   * Not a plain <a href>: the endpoint needs an Authorization header, and it
   * regenerates the mesh rather than serving a stored file, so it takes a
   * second or so and can fail with a message worth showing.
   */
  async function download(design: MoldDesign, kind: "positive" | "mold", quality: string) {
    const token = `${design.id}:${kind}:${quality}`;
    setBusyDownload(token);
    setError(null);
    try {
      const blob = await api.getBlob(
        `/mold-designer/designs/${design.id}/files/${kind}?quality=${quality}`,
      );
      const href = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = href;
      anchor.download = `${design.name}_${kind}_${quality}.stl`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      // Revoked on a later tick: Safari aborts the download if the object URL
      // disappears in the same one.
      setTimeout(() => URL.revokeObjectURL(href), 10_000);
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : `Could not build the ${kind} file.`);
    } finally {
      setBusyDownload(null);
    }
  }

  async function remove(design: MoldDesign) {
    if (!window.confirm(`Delete "${design.name}"? The STLs can't be downloaded again afterwards.`)) {
      return;
    }
    setError(null);
    try {
      await api.delete(`/mold-designer/designs/${design.id}`);
      designs.reload();
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Could not delete the design.");
    }
  }

  if (options.loading) return <Loading label="Loading the mold designer..." />;
  if (options.error) return <ErrorState message={options.error} />;
  if (!options.data || !values) return <Loading label="Loading the mold designer..." />;

  const qualities = Object.entries(options.data.resolutions).sort((a, b) => b[1] - a[1]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Mold Designer</h1>
          <p className="page-subtitle">
            Turn a place into a printable topographic piece and a casting mold. Preview is free;
            saving keeps the recipe so the files can be rebuilt for any printer.
          </p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="detail-section">
        <h2>Where</h2>
        <div className="form-card">
          <div className="field-grid">
            <label>
              Place
              <input
                value={place}
                onChange={(e) => setPlace(e.target.value)}
                placeholder="Monterey, California"
              />
            </label>
            <label>
              Miles across
              <input
                type="number"
                min={1}
                max={500}
                value={miles}
                onChange={(e) => setMiles(e.target.value)}
              />
            </label>
            <label>
              Design name
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="monterey_bay"
                maxLength={120}
              />
            </label>
          </div>
          <p className="page-subtitle">
            A name like "Portland" may match somewhere unexpected — add a state or country. You can
            also type coordinates as <code>lat, lon</code>.
          </p>
        </div>
      </div>

      <div className="detail-section">
        <h2>Settings</h2>
        <div className="form-card">
          {groupFields(options.data.fields).map(([group, fields]) => (
            <fieldset key={group} style={{ border: 0, padding: 0, margin: "0 0 18px" }}>
              <legend className="stat-label" style={{ fontWeight: 600, marginBottom: 8 }}>
                {group}
              </legend>
              <div className="field-grid">
                {fields.map((field) => (
                  <SettingInput
                    key={field.name}
                    field={field}
                    value={values[field.name]}
                    inertReason={inert[field.name]}
                    onChange={(next) => setValues({ ...values, [field.name]: next })}
                  />
                ))}
              </div>
            </fieldset>
          ))}
          <p className="page-subtitle">
            Greyed-out settings have no effect on the look you've chosen. Mesh detail isn't here —
            it's picked per download, below.
          </p>
          <div className="form-actions">
            <button className="btn-secondary" onClick={runPreview} disabled={previewing || saving}>
              {previewing ? "Building preview..." : "Preview"}
            </button>
            <button className="btn-primary" onClick={save} disabled={saving || previewing}>
              {saving ? "Saving..." : "Save design"}
            </button>
          </div>
        </div>
      </div>

      {preview && (
        <div className="detail-section">
          <h2>Preview</h2>
          <div className="form-card">
            <img
              src={`data:image/png;base64,${preview.png_base64}`}
              alt="Shaded view of the finished piece, seen from above"
              style={{ maxWidth: 360, width: "100%", borderRadius: 8, display: "block" }}
            />
            <dl className="detail-grid" style={{ marginTop: 12 }}>
              {Object.entries(preview.info)
                .filter(([key, value]) => value !== null && key in MOLD_INFO_LABELS)
                .map(([key, value]) => (
                  <div key={key}>
                    <dt>{MOLD_INFO_LABELS[key]}</dt>
                    <dd>{formatNumber(value as number)}</dd>
                  </div>
                ))}
            </dl>
            <p className="page-subtitle">
              This is the finished piece, not the map — the smoothing, terraces and outline are all
              already applied. Nothing has been saved yet.
            </p>
          </div>
        </div>
      )}

      <div className="detail-section">
        <h2>Saved designs</h2>
        {designs.loading && <Loading label="Loading designs..." />}
        {designs.error && <ErrorState message={designs.error} />}
        {designs.data?.length === 0 && (
          <EmptyState label="No designs yet. Preview one above, then save it." />
        )}
        {designs.data && designs.data.length > 0 && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Design</th>
                <th>Piece</th>
                <th>Area</th>
                <th>Download</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {designs.data.map((design) => (
                <tr key={design.id}>
                  <td>
                    <DesignPreview design={design} />
                  </td>
                  <td>
                    {String(design.settings.size_mm)} mm {String(design.settings.shape)}
                    <div className="page-subtitle">{String(design.settings.style)}</div>
                  </td>
                  <td>
                    {design.place_query ?? "Box"}
                    {design.miles ? (
                      <div className="page-subtitle">{design.miles} miles across</div>
                    ) : null}
                  </td>
                  <td>
                    {qualities.map(([quality, mm]) => (
                      <div key={quality} style={{ marginBottom: 4 }}>
                        <span className="page-subtitle" style={{ marginRight: 6 }}>
                          {quality} ({mm} mm)
                        </span>
                        {(["positive", "mold"] as const).map((kind) => (
                          <button
                            key={kind}
                            className="btn-secondary"
                            style={{ marginRight: 4 }}
                            disabled={busyDownload !== null}
                            onClick={() => download(design, kind, quality)}
                          >
                            {busyDownload === `${design.id}:${kind}:${quality}`
                              ? "Building..."
                              : kind}
                          </button>
                        ))}
                      </div>
                    ))}
                  </td>
                  <td>
                    <button className="btn-secondary" onClick={() => remove(design)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="detail-section">
        {/* Required by the data providers, not a courtesy: Nominatim's usage
            policy asks for attribution, and NOAA credit is expected practice. */}
        {options.data.attribution.map((line) => (
          <p key={line} className="page-subtitle">
            {line}
          </p>
        ))}
      </div>
    </div>
  );
}

function formatNumber(value: number): string {
  if (Math.abs(value) >= 100) return value.toFixed(0);
  if (Math.abs(value) >= 10) return value.toFixed(1);
  return value.toFixed(2);
}

/** The saved design's preview, fetched with auth and shown as a thumbnail. */
function DesignPreview({ design }: { design: MoldDesign }) {
  const [src, setSrc] = useState<string | null>(null);

  useEffect(() => {
    if (!design.preview_url) return;
    let cancelled = false;
    let objectUrl: string | null = null;
    api
      .getBlob(design.preview_url)
      .then((blob) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(blob);
        setSrc(objectUrl);
      })
      .catch(() => setSrc(null));
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [design.preview_url]);

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
      {src ? (
        <img
          src={src}
          alt=""
          width={56}
          height={56}
          // contain, not cover: a round or oval piece is distinguished by its
          // outline, and cover crops exactly that away.
          style={{
            borderRadius: 6,
            objectFit: "contain",
            flexShrink: 0,
            background: "var(--surface-2)",
          }}
        />
      ) : (
        <div style={{ width: 56, height: 56, borderRadius: 6, background: "var(--surface-2)" }} />
      )}
      <div>
        <strong>{design.name}</strong>
        <div className="page-subtitle">{new Date(design.created_at).toLocaleDateString()}</div>
      </div>
    </div>
  );
}

function SettingInput({
  field,
  value,
  inertReason,
  onChange,
}: {
  field: MoldField;
  value: SettingValue;
  inertReason?: string;
  onChange: (next: SettingValue) => void;
}) {
  // Inert fields stay editable but are visibly dimmed and explain themselves.
  // Disabling them outright would hide what they're for, which is the question
  // the original desktop tool's owner actually asked.
  const dimmed = inertReason !== undefined;

  if (field.type === "bool") {
    // Laid out like the other fields — label row, control, then help — so it
    // lines up in the grid instead of running label and help together.
    return (
      <label style={dimmed ? { opacity: 0.5 } : undefined}>
        {field.label}
        <span style={{ display: "flex", alignItems: "center", minHeight: 34 }}>
          <input
            type="checkbox"
            checked={Boolean(value)}
            onChange={(e) => onChange(e.target.checked)}
          />
        </span>
        <span className="page-subtitle">{inertReason ?? field.help}</span>
      </label>
    );
  }

  return (
    <label style={dimmed ? { opacity: 0.5 } : undefined}>
      {field.label}
      {field.type === "choice" ? (
        <select value={String(value)} onChange={(e) => onChange(e.target.value)}>
          {(field.choices ?? []).map((choice) => (
            <option key={choice} value={choice}>
              {choice}
            </option>
          ))}
        </select>
      ) : (
        <input
          type="number"
          value={String(value)}
          min={field.min ?? undefined}
          max={field.max ?? undefined}
          step={field.integer ? 1 : "any"}
          onChange={(e) => {
            const next = e.target.value === "" ? "" : Number(e.target.value);
            onChange(typeof next === "number" && Number.isFinite(next) ? next : (value as number));
          }}
        />
      )}
      <span className="page-subtitle">{inertReason ?? field.help}</span>
    </label>
  );
}

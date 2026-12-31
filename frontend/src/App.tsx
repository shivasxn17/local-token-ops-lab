import { useEffect, useState } from "react";
import type { FormEvent } from "react";

type Profile = {
  citizenship: string;
  passport_country: string;
  travel_style: string;
  dietary_preferences: string;
  accessibility_needs: string;
  health_notes: string;
};

type Plan = {
  itinerary: string;
  visa_guidance: string[];
  booking_integrations_connected: boolean;
};

type Health = {
  status: string;
  model_provider: string;
  model: string;
  encrypted_profile_storage_configured: boolean;
};

const emptyProfile: Profile = {
  citizenship: "",
  passport_country: "",
  travel_style: "",
  dietary_preferences: "",
  accessibility_needs: "",
  health_notes: "",
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

function App() {
  const [profile, setProfile] = useState<Profile>(emptyProfile);
  const [health, setHealth] = useState<Health | null>(null);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [error, setError] = useState("");
  const [profileMessage, setProfileMessage] = useState("");
  const [loadingPlan, setLoadingPlan] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);

  useEffect(() => {
    Promise.all([
      request<Health>("/api/health"),
      request<{ profile: Profile | null }>("/api/profile"),
    ])
      .then(([server, saved]) => {
        setHealth(server);
        if (saved.profile) setProfile(saved.profile);
      })
      .catch((cause: Error) => setError(cause.message));
  }, []);

  function updateProfile(field: keyof Profile, value: string) {
    setProfile((current) => ({ ...current, [field]: value }));
  }

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSavingProfile(true);
    setError("");
    setProfileMessage("");
    try {
      await request("/api/profile", {
        method: "PUT",
        body: JSON.stringify(profile),
      });
      setProfileMessage("Your traveler preferences were saved encrypted on this device.");
      const currentHealth = await request<Health>("/api/health");
      setHealth(currentHealth);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setSavingProfile(false);
    }
  }

  async function createPlan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    setLoadingPlan(true);
    setPlan(null);
    setError("");
    try {
      const result = await request<Plan>("/api/plan", {
        method: "POST",
        body: JSON.stringify({
          origin: formData.get("origin"),
          destination: formData.get("destination"),
          start_date: formData.get("start_date"),
          end_date: formData.get("end_date"),
          travelers: Number(formData.get("travelers")),
          budget: formData.get("budget"),
          interests: formData.get("interests"),
        }),
      });
      setPlan(result);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setLoadingPlan(false);
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Wayfarer home">
          <span className="brand-mark">W</span>
          <span>wayfarer</span>
        </a>
        <div className="local-badge"><span /> LOCAL-FIRST TRAVEL PLANNER</div>
      </header>

      <section className="hero">
        <div className="eyebrow"><span className="eyebrow-line" /> YOUR NEXT CHAPTER STARTS HERE</div>
        <h1>Make room for<br /><em>the unexpected.</em></h1>
        <p>Thoughtful trip ideas, shaped around the way you travel. Your profile stays on your device.</p>
        <div className="model-chip">
          <span className={`status-dot ${health ? "ready" : ""}`} />
          {health ? `${health.model_provider} · ${health.model}` : "Checking local model…"}
        </div>
      </section>

      {error && <div className="alert" role="alert">{error}</div>}

      <div className="content-grid">
        <section className="panel trip-panel">
          <div className="panel-heading">
            <div className="panel-icon">✳</div>
            <div><div className="eyebrow small">START WITH A PLACE</div><h2>Plan a getaway</h2></div>
          </div>
          <form onSubmit={createPlan} className="form-grid">
            <label>Leaving from<input name="origin" placeholder="e.g. Seattle" minLength={2} required /></label>
            <label>Going to<input name="destination" placeholder="e.g. Kyoto, Japan" minLength={2} required /></label>
            <label>Depart<input name="start_date" type="date" required /></label>
            <label>Return<input name="end_date" type="date" required /></label>
            <label>Travelers<input name="travelers" type="number" min="1" max="20" defaultValue="1" required /></label>
            <label>Budget range<input name="budget" placeholder="e.g. $2,000–3,000" /></label>
            <label className="wide">What are you drawn to?<textarea name="interests" rows={3} placeholder="Food markets, quiet gardens, architecture, a little adventure…" /></label>
            <button className="primary-button wide" type="submit" disabled={loadingPlan}>
              {loadingPlan ? "Dreaming up your trip…" : "Build my trip"} <span aria-hidden="true">↗</span>
            </button>
          </form>
        </section>

        <section className="panel profile-panel">
          <div className="panel-heading">
            <div className="panel-icon warm">⌂</div>
            <div><div className="eyebrow small">MADE FOR YOU</div><h2>Your travel notes</h2></div>
          </div>
          <p className="panel-intro">Save preferences once and your planner can keep them in mind next time.</p>
          <form onSubmit={saveProfile} className="profile-form">
            <div className="form-grid">
              <label>Citizenship<input value={profile.citizenship} onChange={(e) => updateProfile("citizenship", e.target.value)} placeholder="e.g. Canadian" /></label>
              <label>Passport issued by<input value={profile.passport_country} onChange={(e) => updateProfile("passport_country", e.target.value)} placeholder="e.g. Canada" /></label>
              <label className="wide">Travel style<input value={profile.travel_style} onChange={(e) => updateProfile("travel_style", e.target.value)} placeholder="Slow mornings, local neighborhoods…" /></label>
              <label className="wide">Food preferences<input value={profile.dietary_preferences} onChange={(e) => updateProfile("dietary_preferences", e.target.value)} placeholder="Vegetarian, allergies, or none" /></label>
              <label className="wide">Accessibility preferences<input value={profile.accessibility_needs} onChange={(e) => updateProfile("accessibility_needs", e.target.value)} placeholder="Step-free routes, minimal stairs…" /></label>
              <label className="wide">Optional health considerations<textarea value={profile.health_notes} onChange={(e) => updateProfile("health_notes", e.target.value)} rows={2} placeholder="Only share what you'd like the planner to consider." /></label>
            </div>
            <button className="secondary-button" type="submit" disabled={savingProfile}>
              {savingProfile ? "Saving…" : "Save my notes"}
            </button>
            {profileMessage && <p className="success-message" role="status">{profileMessage}</p>}
            <p className="privacy-note">
              {health?.encrypted_profile_storage_configured
                ? "Encrypted profile storage is on. The key stays in your local environment."
                : "Profile saving is off until you configure a local encryption key. Your entries are not sent to a cloud profile service."}
            </p>
          </form>
        </section>
      </div>

      {plan && (
        <section className="panel result-panel" aria-live="polite">
          <div className="panel-heading">
            <div className="panel-icon">✦</div>
            <div><div className="eyebrow small">A FIRST DRAFT, JUST FOR YOU</div><h2>Your trip, taking shape</h2></div>
          </div>
          <article className="itinerary">{plan.itinerary}</article>
          <div className="visa-box">
            <h3>Before you go · entry requirements</h3>
            <p>We haven’t verified live visa rules. Please confirm current requirements with official government sources:</p>
            <ul>{plan.visa_guidance.map((item) => <li key={item}>{item}</li>)}</ul>
          </div>
          <p className="result-footnote">Draft itinerary only · no availability or bookings checked · confirm details with providers.</p>
        </section>
      )}

      <footer>
        <span>Made for curious people.</span>
        <span>Local model · Local profile · Your call</span>
      </footer>
    </main>
  );
}

export default App;

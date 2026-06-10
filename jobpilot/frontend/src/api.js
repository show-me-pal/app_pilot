// Tiny fetch wrapper around the JobPilot API.
const json = (r) => {
  if (!r.ok) return r.text().then((t) => Promise.reject(new Error(t || r.statusText)));
  return r.json();
};

export const api = {
  health: () => fetch("/api/health").then(json),

  listProfiles: () => fetch("/api/profiles").then(json),

  createProfile: (body) =>
    fetch("/api/profiles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json),

  updateProfile: (id, body) =>
    fetch(`/api/profiles/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json),

  ingest: (profile_id) =>
    fetch("/api/jobs/ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile_id }),
    }).then(json),

  listMatches: (profileId, status) => {
    const q = new URLSearchParams({ profile_id: profileId });
    if (status) q.set("status", status);
    return fetch(`/api/matches?${q}`).then(json);
  },

  tailor: (matchId) =>
    fetch(`/api/matches/${matchId}/tailor`, { method: "POST" }).then(json),

  setStatus: (matchId, status) =>
    fetch(`/api/matches/${matchId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }).then(json),
};

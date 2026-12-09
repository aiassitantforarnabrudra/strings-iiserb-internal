// Internal site: serves the static files (ASSETS binding) and one small API used by the
// arXivWatch "Add paper" box: POST /api/arxivwatch {paper, who, why}. It opens an issue labelled
// "arxivwatch", which the "arXivWatch from the form" workflow then processes. Only logged-in members
// reach this (Cloudflare Access covers the whole site). Needs the secret GITHUB_TOKEN: a fine-grained
// token with Issues: read & write on this repository only, set in the Cloudflare dashboard.
const REPO = "aiassitantforarnabrudra/strings-iiserb-internal";
const NAMES = ["Nihit Agarwal", "Prachiti Prasad Athalye", "Biswajit Bhowmick", "Aakash Kumar",
  "Chiranjeeb Mahato", "Arnab Rudra", "Rahul Shaw"];
const ID = /(\d{4}\.\d{4,5}|[a-z][a-z-]+(?:\.[A-Z]{2})?\/\d{7})(?:v\d+)?/g;
const INSPIRE = /inspirehep\.net\/(?:api\/)?(?:literature|record)\/(\d+)/g;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/arxivwatch") return addPaper(request, env, url);
    return env.ASSETS.fetch(request);
  },
};

function reply(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
}

export async function addPaper(request, env, url) {
  if (request.method !== "POST") return reply({ ok: false, error: "Use the Add box on the arXivWatch tab." }, 405);
  const origin = request.headers.get("origin");
  if (origin && origin !== url.origin) return reply({ ok: false, error: "Not allowed from another site." }, 403);
  if (!(request.headers.get("content-type") || "").includes("application/json")) return reply({ ok: false, error: "Bad request." }, 400);
  if (!env.GITHUB_TOKEN) return reply({ ok: false, error: "not-set-up" }, 503);
  let data;
  try { data = await request.json(); } catch { return reply({ ok: false, error: "Bad request." }, 400); }
  const who = String(data.who || "");
  if (!NAMES.includes(who)) return reply({ ok: false, error: "Please pick your name." }, 400);
  const text = String(data.paper || "");
  const inspire = [...new Set([...text.matchAll(INSPIRE)].map((m) => `https://inspirehep.net/literature/${m[1]}`))];
  const arxiv = [...new Set([...text.replace(INSPIRE, " ").matchAll(ID)].map((m) => m[1]))];
  const ids = [...arxiv, ...inspire].slice(0, 10);   // INSPIRE links are turned into arXiv numbers by the workflow
  if (!ids.length) return reply({ ok: false, error: "I couldn't find an arXiv number. Write it like 2606.27928, or paste an arxiv.org or inspirehep.net link." }, 400);
  const why = String(data.why || "").replace(/\s+/g, " ").trim().slice(0, 600);
  const body = `### arXiv paper\n\n${ids.join("\n")}\n\n### Nominated by\n\n${who}\n\n### Why read it?\n\n${why || "_No response_"}\n`;
  const gh = await fetch(`https://api.github.com/repos/${REPO}/issues`, {
    method: "POST",
    headers: {
      authorization: `Bearer ${env.GITHUB_TOKEN}`,
      accept: "application/vnd.github+json",
      "x-github-api-version": "2022-11-28",
      "user-agent": "arxivwatch-box",
      "content-type": "application/json",
    },
    body: JSON.stringify({ title: `[arXivWatch] ${ids.map((x) => x.replace("https://inspirehep.net/literature/", "INSPIRE ")).join(", ")} (from the website)`, labels: ["arxivwatch"], body }),
  });
  if (!gh.ok) return reply({ ok: false, error: `GitHub said ${gh.status}. Try again in a minute, or email the secretary.` }, 502);
  const issue = await gh.json();
  return reply({ ok: true, who, ids, issue: issue.number });
}

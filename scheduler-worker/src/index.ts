const CRON_TO_WORKFLOW: Readonly<Record<string, string>> = {
  "0 7,11,15,19 * * *": "autopost_knmpractice_carousels.yml",
  "15 */3 * * *": "daily_instagram_reels.yml",
  "45 7,13,19 * * *": "first_30_days_instagram.yml",
};

async function sleep(ms: number): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, ms));
}

async function dispatchGithubWorkflow(
  env: Env,
  workflowFile: string,
  cron: string,
  scheduledTime: number,
): Promise<void> {
  const url = `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${workflowFile}/dispatches`;
  const maxAttempts = 3;

  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    const resp = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_PAT}`,
        Accept: "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "jmt-social-scheduler-cloudflare-worker/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
      },
      body: JSON.stringify({ ref: env.GITHUB_REF }),
    });

    if (resp.status === 204 || (resp.status >= 200 && resp.status < 300)) {
      await resp.body?.cancel();
      console.log(
        JSON.stringify({
          event: "workflow_dispatched",
          cron,
          workflow: workflowFile,
          repo: env.GITHUB_REPO,
          ref: env.GITHUB_REF,
          scheduledAt: new Date(scheduledTime).toISOString(),
          attempt,
          status: resp.status,
        }),
      );
      return;
    }

    if (attempt < maxAttempts && (resp.status >= 500 || resp.status === 429)) {
      await resp.body?.cancel();
      const delayMs = 250 * 2 ** (attempt - 1);
      console.error(
        JSON.stringify({
          event: "workflow_dispatch_retry",
          cron,
          workflow: workflowFile,
          attempt,
          status: resp.status,
          delayMs,
        }),
      );
      await sleep(delayMs);
      continue;
    }

    await resp.body?.cancel();
    console.error(
      JSON.stringify({
        event: "workflow_dispatch_failed",
        cron,
        workflow: workflowFile,
        attempt,
        status: resp.status,
      }),
    );
    throw new Error(`GitHub workflow_dispatch failed for ${workflowFile} with HTTP ${resp.status}`);
  }
}

export default {
  async fetch(): Promise<Response> {
    return Response.json({ status: "scheduled-only", worker: "jmt-social-scheduler" }, { status: 404 });
  },

  async scheduled(controller: ScheduledController, env: Env, _ctx: ExecutionContext): Promise<void> {
    const workflowFile = CRON_TO_WORKFLOW[controller.cron];
    if (!workflowFile) {
      console.error(JSON.stringify({ event: "unknown_cron", cron: controller.cron }));
      return;
    }
    await dispatchGithubWorkflow(env, workflowFile, controller.cron, controller.scheduledTime);
  },
} satisfies ExportedHandler<Env>;

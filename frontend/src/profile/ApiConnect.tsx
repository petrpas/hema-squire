import { useTranslation } from "react-i18next";

import CopyButton from "../CopyButton";

/** How a token is used (spec `profile-page`, The API tab shows how to
 *  connect): the Claude Code command for Squire's MCP server, the same entry
 *  for a project's `.mcp.json`, and the address of the v1 reference.
 *
 *  Built from the address this page was served from, which is the
 *  deployment's own. No snippet carries a token: each reads it from the
 *  `HSQ_TOKEN` environment variable, which Claude Code expands in the header
 *  when it connects (checked for the `claude mcp add` form, design
 *  add-organizer-mcp D6), and which the agent's `curl` commands read too. */
export default function ApiConnect() {
  const { t } = useTranslation();
  const origin = window.location.origin;
  const server = `${origin}/api/mcp`;
  const reference = `${origin}/api/v1/docs`;
  const command = `claude mcp add --transport http hsq ${server} --header 'Authorization: Bearer \${HSQ_TOKEN}'`;
  const project = JSON.stringify(
    {
      mcpServers: {
        hsq: {
          type: "http",
          url: server,
          headers: { Authorization: `Bearer \${HSQ_TOKEN}` },
        },
      },
    },
    null,
    2,
  );
  const copied = t("profile.api.connect.copied");

  return (
    <section className="rail-card api-connect">
      <h2>{t("profile.api.connect.title")}</h2>
      <p>{t("profile.api.connect.lead")}</p>
      <h3>{t("profile.api.connect.command")}</h3>
      <div className="api-snippet">
        <pre>
          <code>{command}</code>
        </pre>
        <CopyButton value={command} label={t("profile.api.connect.copyCommand")} done={copied} />
      </div>
      <h3>{t("profile.api.connect.project")}</h3>
      <div className="api-snippet">
        <pre>
          <code>{project}</code>
        </pre>
        <CopyButton value={project} label={t("profile.api.connect.copyProject")} done={copied} />
      </div>
      <p className="rail-hint">{t("profile.api.connect.approval")}</p>
      <h3>{t("profile.api.connect.reference")}</h3>
      <div className="api-snippet">
        <a href={reference}>{reference}</a>
        <CopyButton
          value={reference}
          label={t("profile.api.connect.copyReference")}
          done={copied}
        />
      </div>
      <p className="rail-hint">{t("profile.api.connect.referenceHint")}</p>
    </section>
  );
}

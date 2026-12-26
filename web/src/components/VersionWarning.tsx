import type { S } from "../api/client";

/** Shown when the game runs another version of the plugin than the back end. */
export function VersionWarning({ health }: { health: S["Health"] | undefined }) {
  const plugin = health?.plugin_version;
  if (!plugin || plugin === health.version) return null;
  return (
    <p className="error" role="alert">
      The game last connected with plugin {plugin}, but the back end is {health.version}. Run{" "}
      <code>tools\update-plugin.cmd</code> from the repository (or copy <code>plugins/EVO</code> into
      the game&apos;s <code>plugins</code> folder) and type <code>/lua ReloadInterface()</code> in
      game. If the plugin is the newer one, run{" "}
      <code>docker compose up -d --build</code>.
    </p>
  );
}

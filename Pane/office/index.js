// Mac Excel calls back into OSF.ScriptMessaging by name from its WebKit host.
// Publish the module bindings before the asynchronous host replies.
import { Office, Excel, OfficeCore, OfficeExtension, Microsoft, OSF, OTel } from "./excel/index.js";

// These switches are specific to the pinned package. A strict same-origin CSP
// also limits the task pane's requests. Neither changes Excel's own settings.
OSF.AppTelemetry.enableTelemetry = false;
OTel.OTelLogger.Enabled = false;
Object.assign(window, { Office, Excel, OfficeCore, OfficeExtension, Microsoft, OSF });
export { Office, Excel };

# Read-only MCP transport

The existing API can host a native Streamable HTTP endpoint at /mcp/ by enabling ENABLE_HOSTED_MCP=true. No new service is required. Set MCP_ALLOWED_HOSTS to the exact API host (include the local test host only during tests). The application uses the Python MCP SDK v1, stateless HTTP with JSON responses.

An authorized member issues a scoped credential through Settings > Integration access. Configure a compatible MCP client to send the credential as an Authorization bearer header on every request. Do not include it in URLs, repository files, screenshots, or chat. The server resolves the organization and user from the credential, not from tool arguments. It rechecks membership, expiration, revocation and configured email verification. Browser origins and standalone SSE are rejected. All business tools exposed are read-only; no purchase, approval or execution action is exposed. Credential revocation immediately prevents subsequent requests.

The local stdio bridge remains available. Verify the native HTTP initialization, tools/list, tools/call, resources/list/read, expiry and revocation against a disposable environment before enabling the hosted setting. This is scoped private-token access, not a public OAuth-discovery service. Keep disabled until the hosting security review is complete.

Reference: https://github.com/modelcontextprotocol/python-sdk/tree/v1.26.0

Both workspaces expose Integration access under Settings. The hosted endpoint is enabled only as an authenticated, scoped read-only service; its native session manager has started successfully. Actual remote authenticated invocation still requires an authorized private client credential. Never copy that credential into chat. The deployment security review remains open.

export { fetchHealth, HealthResponseSchema } from "./healthClient";
export type { HealthResponse } from "./healthClient";
export {
  listFolders,
  addFolder,
  removeFolder,
  FolderApiError,
  ListFoldersResponseSchema,
} from "./folders";
export type { ListFoldersResponse } from "./folders";
export {
  getCurrentIndexingRun,
  getDocumentCount,
  startIndexingRun,
  IndexingApiError,
  IndexingAlreadyRunningError,
  IndexingRunStatusSchema,
  AlreadyRunningResponseSchema,
  DocumentCountResponseSchema,
} from "./indexing";
export type { IndexingRunStatus, AlreadyRunningResponse, DocumentCountResponse } from "./indexing";
export {
  ChatHistoryMessageSchema,
  ChatMessageRequestSchema,
  ChatTokenEventPayloadSchema,
  ChatCitationEventPayloadSchema,
  ChatErrorEventPayloadSchema,
  ChatDoneEventPayloadSchema,
} from "./chat";
export type {
  ChatHistoryMessage,
  ChatMessageRequest,
  ChatTokenEventPayload,
  ChatCitationEventPayload,
  ChatErrorEventPayload,
  ChatDoneEventPayload,
} from "./chat";

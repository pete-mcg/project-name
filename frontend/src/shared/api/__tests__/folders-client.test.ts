import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { listFolders, addFolder, removeFolder, FolderApiError } from "../folders";

const folder = {
  id: "f1",
  path: "/abs/path",
  addedAt: "2026-01-01T00:00:00Z",
};

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("folders client", () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  describe("listFolders", () => {
    it("well-formed response -> parses well-formed response", async () => {
      fetchMock.mockResolvedValueOnce(
        jsonResponse(200, { folders: [folder], recoveryFailed: false }),
      );
      const out = await listFolders();
      expect(out.folders).toHaveLength(1);
      expect(out.folders[0]?.path).toBe("/abs/path");
      expect(out.recoveryFailed).toBe(false);
      expect(fetchMock).toHaveBeenCalledWith("/api/folders");
    });

    it("malformed payload missing recoveryFailed -> rejects malformed payload missing recoveryFailed", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse(200, { folders: [folder] }));
      await expect(listFolders()).rejects.toBeDefined();
    });
  });

  describe("addFolder", () => {
    it("JSON body and returns parsed folder on 201 -> posts JSON body and returns parsed folder on 201", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse(201, folder));
      const out = await addFolder({ path: "/abs/path" });
      expect(out).toEqual(folder);
      expect(fetchMock).toHaveBeenCalledWith("/api/folders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: "/abs/path" }),
      });
    });

    it("FolderApiError on 400 carrying detail -> throws FolderApiError on 400 carrying detail", async () => {
      fetchMock.mockResolvedValueOnce(
        jsonResponse(400, { detail: "Folder cannot be used: not a directory" }),
      );
      await expect(addFolder({ path: "/bad" })).rejects.toMatchObject({
        name: "FolderApiError",
        status: 400,
        detail: "Folder cannot be used: not a directory",
      });
    });

    it("FolderApiError on 409 -> throws FolderApiError on 409", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse(409, { detail: "Folder already exists" }));
      const err = await addFolder({ path: "/dup" }).catch((e) => e);
      expect(err).toBeInstanceOf(FolderApiError);
      expect(err.status).toBe(409);
      expect(err.detail).toBe("Folder already exists");
    });
  });

  describe("removeFolder", () => {
    it("on 204 -> resolves on 204", async () => {
      fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
      await expect(removeFolder("f1")).resolves.toBeUndefined();
      expect(fetchMock).toHaveBeenCalledWith("/api/folders/f1", { method: "DELETE" });
    });

    it("FolderApiError on 404 with body detail -> throws FolderApiError on 404 with body detail", async () => {
      fetchMock.mockResolvedValueOnce(jsonResponse(404, { detail: "Folder not found" }));
      const err = await removeFolder("missing").catch((e) => e);
      expect(err).toBeInstanceOf(FolderApiError);
      expect(err.status).toBe(404);
      expect(err.detail).toBe("Folder not found");
    });
  });
});

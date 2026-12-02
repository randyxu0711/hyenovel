# hyenovel web

Hyenovel 的 dashboard，以 Vite、React 與 TypeScript 建置。資料全部來自 den 的 `/api`，前端不直接存取資料庫。

## 使用

`npm run build` 輸出 `web/dist`，由 den 以同源方式提供。在 repo 根目錄執行 `python -m den.open`，會以一次性啟動碼換取 cookie 並開啟瀏覽器（啟動碼 120 秒內有效；WSL 無法自動開啟時，請手動開啟印出的網址）。舊版介面位於 `/journey`。

## 開發

1. 啟動 den：`python -m den`（呼叫任一 MCP tool 時，shim 也會自動啟動 den）。
2. `cd web && npm install && npm run dev`，開啟 http://localhost:5173。vite 會把 `/api` 代理到 den 並附上 token。
3. 測試：`npm test`；型別檢查：`npm run typecheck`。

den 未啟動時，畫面顯示 503 提示。

## 邊界

- API 呼叫集中在 `src/data/client.ts` 與 `src/dash/api.ts`。
- 座標與診斷由 den 計算，前端只負責呈現。

# Changelog

## [0.1.3](https://github.com/pete-mcg/local-rag/compare/v0.1.2...v0.1.3) (2026-06-18)


### Bug Fixes

* release please failed to update uv.lock ([bfdb509](https://github.com/pete-mcg/local-rag/commit/bfdb5090e76d708dc100b5fc57d715c0662d2af5))
* release please failed to update uv.lock ([#21](https://github.com/pete-mcg/local-rag/issues/21)) ([556a02b](https://github.com/pete-mcg/local-rag/commit/556a02b6b13ed6e98999fc3d17d0dd17a08a376b))


### Maintenance

* **release:** merge dev into main for release. ([#22](https://github.com/pete-mcg/local-rag/issues/22)) ([6dcddfd](https://github.com/pete-mcg/local-rag/commit/6dcddfd3d1df1fd206f403a68830186524c937c8))
* **sync:** sync main back into dev ([8ef61d6](https://github.com/pete-mcg/local-rag/commit/8ef61d60f5ddd73065ce24d47f36cbac65551da8))

## [0.1.2](https://github.com/pete-mcg/local-rag/compare/v0.1.1...v0.1.2) (2026-06-18)


### Features

* setup commitlint on PR title. ([#17](https://github.com/pete-mcg/local-rag/issues/17)) ([cc892aa](https://github.com/pete-mcg/local-rag/commit/cc892aa7bb4f56f255b98baef2acb1389be5d83b))


### Bug Fixes

* adding boilerplate and fixes to Release Please. ([#15](https://github.com/pete-mcg/local-rag/issues/15)) ([affe93e](https://github.com/pete-mcg/local-rag/commit/affe93e982e09433e50d068d667a50c773126946))
* package tags, filenames and remove dependency review. ([#14](https://github.com/pete-mcg/local-rag/issues/14)) ([2917786](https://github.com/pete-mcg/local-rag/commit/29177868cbdcbfb133169485df827bf9442a02c4))


### Maintenance

* explicit about pull_request types for GitHub actions triggers. ([37be3a2](https://github.com/pete-mcg/local-rag/commit/37be3a2bc3910ef616b282332cd33f707021e37d))
* Node action runtimes from node20 to node24. ([#16](https://github.com/pete-mcg/local-rag/issues/16)) ([a2e8c0c](https://github.com/pete-mcg/local-rag/commit/a2e8c0c231f467e7712dfca3e445748ec3d3f826))
* **release:** merge dev into main for release. ([#18](https://github.com/pete-mcg/local-rag/issues/18)) ([f6f2a53](https://github.com/pete-mcg/local-rag/commit/f6f2a5306853d26da5f8bd00b3fb214314aad3a1))

## [0.1.1](https://github.com/pete-mcg/local-rag/compare/v0.1.0...v0.1.1) (2026-06-17)


### Features

* **backend:** task T0.1 | scaffold monorepo + FastAPI clean-arch with /health endpoint. ([59289c7](https://github.com/pete-mcg/local-rag/commit/59289c7391f17ac3f22591bbe08b1b3d9dc20382))
* **backend:** task T0.4 | bootstrap SQLite migrations + ChromaDB infra behind clean-arch port w/ lifespan wiring. ([0a88f8f](https://github.com/pete-mcg/local-rag/commit/0a88f8f00790b0baa2d93e0482b57f595e7edea0))
* **chat-ui:** task T2.4 | add streaming chat UI. ([969f12a](https://github.com/pete-mcg/local-rag/commit/969f12a49c047967819bef09b5116a5eab4eb3bc))
* **chat-ui:** task T2.4 | complete smoke test. ([9621d2c](https://github.com/pete-mcg/local-rag/commit/9621d2cd8a70682de803ab9ff96a0859a9d87485))
* **chat:** T2.6 | multi-turn context handling with window-trimming. ([5f26de3](https://github.com/pete-mcg/local-rag/commit/5f26de3fdd3abf95ea0cc44e5b8deebf01ff2811))
* **chat:** T2.7 | E2E golden-path for chat (Playwright). ([febe5d1](https://github.com/pete-mcg/local-rag/commit/febe5d1aaf39c4adf7a77c647031335609d427f2))
* **chat:** task T2.1 | add retrieval answer graph. ([af9cc9a](https://github.com/pete-mcg/local-rag/commit/af9cc9a3a88941b68bfb2bf676fb7787cb7dcff7))
* **chat:** task T2.2 | add SSE chat message endpoint. ([f27e7c8](https://github.com/pete-mcg/local-rag/commit/f27e7c8ca26cd55afb180a63c0f45f549e3848e1))
* **chat:** task T2.2b | chat guardrail, indexing-in-progress refusal. ([c80e3d2](https://github.com/pete-mcg/local-rag/commit/c80e3d214b8c88824287b1031519ff940f1157b6))
* **chat:** task T2.3 | stop-generation endpoint & cancellation plumbing. ([f8c629a](https://github.com/pete-mcg/local-rag/commit/f8c629af428ca9ba73d2d9c58e6eadc968ad5495))
* **chat:** task T2.5 | citations UI: inline markers, expandable snippets, no-citation case. ([629d9cb](https://github.com/pete-mcg/local-rag/commit/629d9cb7b0e7960dd5acefb4e93921f828b624aa))
* **folders:** task T1.1 | folder cfg domain + sqlite repo + REST API. ([33b51a8](https://github.com/pete-mcg/local-rag/commit/33b51a8c39e8d376f95a44f14adeabb5634e4f6a))
* **folders:** task T1.2 | folder cfg UI - settings page, add/list/remove. ([edaece7](https://github.com/pete-mcg/local-rag/commit/edaece7b1362781d359337f2a9ba8a88766b9b9f))
* **frontend:** task T0.2 | scaffold Vite 7 + React 19 + TS strict + FSD layout + Vitest with /health round-trip. ([7d7fb44](https://github.com/pete-mcg/local-rag/commit/7d7fb44fbd8a16be81f3a16dfb2dda2c2dc89c2d))
* **frontend:** task T0.3 | add Tailwind 4 + shadcn/ui Button + lucide icon + Playwright smoke spec on HomePage. ([3f32910](https://github.com/pete-mcg/local-rag/commit/3f329102287bd82deb0b7eeba93cd0d0c8d28128))
* **history:** T3.1 | conversation persistence schema, repository, auto-save. ([064b96b](https://github.com/pete-mcg/local-rag/commit/064b96b32c6856e967e140304b43a266708d9c5c))
* **history:** task T3.2 | add conversation history API. ([479273e](https://github.com/pete-mcg/local-rag/commit/479273e2fa06acf0aff8e11fa93203f0463b1f57))
* **history:** task T3.3 | history sidebar, open-conversation flow, empty state, save-unavailable banner. ([d648642](https://github.com/pete-mcg/local-rag/commit/d648642cab3e8aedd02cef9900803b05d9e88dbd))
* **history:** task T3.4 | new-chat action. ([cd0e5cf](https://github.com/pete-mcg/local-rag/commit/cd0e5cf4d90ff751939e001dae7872bf1e0e245f))
* **history:** task T3.5 | delete conversation with confirm dialog & error banner. ([aed4e6a](https://github.com/pete-mcg/local-rag/commit/aed4e6ab1b67869fc75f03a7cc98d3cc8af8d971))
* **history:** task T3.6 | E2E golden-path for history (Playwright). ([fc1d75b](https://github.com/pete-mcg/local-rag/commit/fc1d75b690807d221ca87308cc33237661046458))
* **indexing:** task T1.5 | add run orchestration and failure cleanup. ([0c481b6](https://github.com/pete-mcg/local-rag/commit/0c481b6352ea53c64b9bde46686e7b252313d882))
* **indexing:** task T1.6 | add indexing scheduler and API lifecycle. ([e0f437f](https://github.com/pete-mcg/local-rag/commit/e0f437f8ecba6a57163c78e5e6fa4ee66a93e7d7))
* **indexing:** task T1.7 | indexing progress & summary UI; manual re-index button. ([4aace80](https://github.com/pete-mcg/local-rag/commit/4aace8067e67fbb10d224c6ca3709dae4e778569))
* **infra:** task T0.5 | docker compose stack w/ ollama bootstrap + sqlite/chroma persistence. ([f2ffd9c](https://github.com/pete-mcg/local-rag/commit/f2ffd9ca6b93038bb12719ffec864007c213be2c))
* **infra:** task T0.6 | taskfile + CI baseline. ([a172033](https://github.com/pete-mcg/local-rag/commit/a172033f372e9ee62f459ba856f35c0459053029))
* **ingestion:** task T1.3 | document loaders (PDF/TXT/MD/DOCX) + filesystem walker. ([60f3e34](https://github.com/pete-mcg/local-rag/commit/60f3e34d91a3f4f0c44d66974304c6c49b256a14))
* **ingestion:** task T1.4 | embedding + vector-store pipeline (chunk → embed → upsert). ([e5e1262](https://github.com/pete-mcg/local-rag/commit/e5e126290ff2ba7396e0d876faa56845646540d9))
* **ingestion:** task T1.8 | E2E golden-path for ingestion (Playwright). ([57cd63f](https://github.com/pete-mcg/local-rag/commit/57cd63f59582ae9fa62d929e9035d9e717dfc486))
* **model-setup:** task T4.5 | add settings chat model picker. ([a48da09](https://github.com/pete-mcg/local-rag/commit/a48da094003ead8d8b83944a9ec1788cdd75fff5))
* **model:** task T4.1 | Ollama reachability & health endpoint. ([49243b5](https://github.com/pete-mcg/local-rag/commit/49243b5040cc18d67203a51f3fd1264a439f2769))
* **model:** task T4.2 | persisted chat model selection + per-request wiring. ([dc297b5](https://github.com/pete-mcg/local-rag/commit/dc297b59916abab8c61c0a93489de97c05068b16))
* **model:** task T4.3 | Ollama-unreachable error screen + retry. ([de2dfb9](https://github.com/pete-mcg/local-rag/commit/de2dfb90e2b22e72c5a7ee94552e4ab53c609d4d))
* **model:** task T4.4 | No-folders empty state + corrupt-folder-config recovery. ([8f98456](https://github.com/pete-mcg/local-rag/commit/8f9845659186500b75017286695f3b4d2a66c896))
* Release Please setup. ([8b8de0a](https://github.com/pete-mcg/local-rag/commit/8b8de0adaf980a27732b10b7c7100f13e6def9a4))


### Bug Fixes

* ChromaDB default distance metric is squared LR, not cosine distance. ([462e898](https://github.com/pete-mcg/local-rag/commit/462e898ec6d2ba8871d984a545b1d040028f483f))
* Docker not finding .env ([0700259](https://github.com/pete-mcg/local-rag/commit/0700259f1910ab93ef799abf4cd63426e73adce9))
* test errors. ([619913a](https://github.com/pete-mcg/local-rag/commit/619913ab61b027d302ab275e72dec02518d8ff8f))


### Documentation

* add .agent skills. ([1088707](https://github.com/pete-mcg/local-rag/commit/108870750e973d37e747a208b3d6791dc199e812))
* add mcp. ([6fe7077](https://github.com/pete-mcg/local-rag/commit/6fe70777c07c126d28691b047b39d0113b5c1141))
* add README.md to each layer. ([9821a7d](https://github.com/pete-mcg/local-rag/commit/9821a7d69b8efd8fcf4aef83b776b818d2b54241))
* adding caveman skill and AGENTS.md. ([184e4fa](https://github.com/pete-mcg/local-rag/commit/184e4fa4b56e005a23cf126a7fb1155b8f53a03c))
* adding documentation via Zensical. ([88be012](https://github.com/pete-mcg/local-rag/commit/88be012d31c772f58d1a91ed6a1a2c545cae9570))
* conventions. ([d77305c](https://github.com/pete-mcg/local-rag/commit/d77305c76f6965e70064def445c7c7b403ba7c43))
* delete detailed plan. ([c4523af](https://github.com/pete-mcg/local-rag/commit/c4523af2ad1b55513bd0897468a9c4986fae8a14))
* delete tsbuildinfo. ([879665b](https://github.com/pete-mcg/local-rag/commit/879665b8fc4ca6646ae94f5ae35fbbb2a776a6dd))
* moving files. ([d1914b1](https://github.com/pete-mcg/local-rag/commit/d1914b185d7042ab9b88cb2bb7c0b2e199eaea26))
* **plan:** adding user stories. ([3835672](https://github.com/pete-mcg/local-rag/commit/383567213789feabb066fbb97b79db59adae04cd))
* **plan:** generating plan. ([8c68ea8](https://github.com/pete-mcg/local-rag/commit/8c68ea8df1e7b64bb2a3914c53da393241c705b8))
* **plan:** moving stories wording into plan. ([42127b4](https://github.com/pete-mcg/local-rag/commit/42127b4fa55d23b2c88c5d1e57df4a48dbcde401))
* **plan:** plan update. ([fe11795](https://github.com/pete-mcg/local-rag/commit/fe1179597faa09a850df96e6878fcb423efe1c96))
* **plan:** setup user task. ([9b0271a](https://github.com/pete-mcg/local-rag/commit/9b0271ac58afe3547737aea25200380c2c9eb473))
* **plan:** update filename. ([c6dccd6](https://github.com/pete-mcg/local-rag/commit/c6dccd6cc473c07fcdee59d855103c8adaf45081))
* **plan:** update with tech-stack.md ([a583741](https://github.com/pete-mcg/local-rag/commit/a5837416a407b28f9bf8dc2758d1fb3b3ebe2230))
* remove detailed plan and mvoe progress notes. ([752d45e](https://github.com/pete-mcg/local-rag/commit/752d45e143fc1bd5c5b4dcaf58d3235b6e5d08dd))
* remove detailed plan. ([f0e0a97](https://github.com/pete-mcg/local-rag/commit/f0e0a97c8d10e6f01919153c967e754ba6ea6490))
* remove plan. ([6992edb](https://github.com/pete-mcg/local-rag/commit/6992edb3e7c5c70e1a5222fc96f200d3b72f853a))
* remove plan. ([e2bc7c2](https://github.com/pete-mcg/local-rag/commit/e2bc7c2f8fe79ce464f1e74315795965c288be0b))
* remove plan. ([a18bdd1](https://github.com/pete-mcg/local-rag/commit/a18bdd11e98d9d7140d67f9c264021a41d96739a))
* remove plan. ([da56624](https://github.com/pete-mcg/local-rag/commit/da56624f9d6b0ba080eb667f8fabb9d821b26a00))
* **skill:** update skill. ([b84b581](https://github.com/pete-mcg/local-rag/commit/b84b581333bab0f9d412464c222d02b94aac562d))
* update .gitignore ([c266082](https://github.com/pete-mcg/local-rag/commit/c266082f137368c462e0bb2d08f45226cdf0d368))
* update doc to fix ci.yml Zensical error. ([58f473b](https://github.com/pete-mcg/local-rag/commit/58f473bab5d4c68e8251491430bc70f2a80993e0))
* update plan and move skills. ([0799f69](https://github.com/pete-mcg/local-rag/commit/0799f697d096a7542e095b7876fc61d5e09c6ce4))
* update plan and skills. ([c678710](https://github.com/pete-mcg/local-rag/commit/c6787108ff25559799ffb78492e491080b2bdaad))
* update plan. ([dde105f](https://github.com/pete-mcg/local-rag/commit/dde105f0e6ca51a31113535a7385434b99e4f444))
* update plan. ([bc823fb](https://github.com/pete-mcg/local-rag/commit/bc823fb8f9d967007bda9f4a9e3b34831b28265f))
* update plan. ([cfb5ee7](https://github.com/pete-mcg/local-rag/commit/cfb5ee7d3bafd0aa448a7dd52257b791478eb343))
* update plan. ([b7e0f7c](https://github.com/pete-mcg/local-rag/commit/b7e0f7c478b9b8c26901459f313d2e6453ecc1f7))
* update plan. ([fbc1fb3](https://github.com/pete-mcg/local-rag/commit/fbc1fb3d66bfad52abe14971e9f73f31d198d3d0))
* update plan. ([0c627ae](https://github.com/pete-mcg/local-rag/commit/0c627ae6ac8306741bd60dc19f29a3415c6bb304))
* update plan. ([31ba517](https://github.com/pete-mcg/local-rag/commit/31ba517c60fddef3d2031ced8f36d184d8d40264))
* update plan. ([c325ff3](https://github.com/pete-mcg/local-rag/commit/c325ff3a4d56630a430b0e4acf1c6bf068bea7ed))
* update plan. ([529a84c](https://github.com/pete-mcg/local-rag/commit/529a84c76fbd1bac853d4d94545b033158c1437d))
* update plan. ([80b60ef](https://github.com/pete-mcg/local-rag/commit/80b60efe3bb3db2f8a3535508740770103d26c94))
* update plan. ([50fffe8](https://github.com/pete-mcg/local-rag/commit/50fffe84b3a198116f0e6e6109a5de477b59a25e))
* update plan. ([470edfa](https://github.com/pete-mcg/local-rag/commit/470edfac6257d5e3da5a34ff2353e5dba287937a))
* update plan. ([2066c3f](https://github.com/pete-mcg/local-rag/commit/2066c3fe888c7abd9f7ec3ff5d3a0ff54c646e6c))
* update plan. ([41a4190](https://github.com/pete-mcg/local-rag/commit/41a4190f06f7c66d619f3fd6adb6b5e5cb12b5fb))
* update plan. ([571c795](https://github.com/pete-mcg/local-rag/commit/571c795cf6ecd678d8f71f518d84c7c6fc3cf007))
* update plan. ([f598c26](https://github.com/pete-mcg/local-rag/commit/f598c266bf3fdc08b4f627261ccf7641002852eb))
* update plan. ([56afd76](https://github.com/pete-mcg/local-rag/commit/56afd766f63495b0913909f180f44f79e519b332))
* update plan. ([95387f4](https://github.com/pete-mcg/local-rag/commit/95387f435f51c19d9ba251fd8a0d9b5cbbdfacb0))
* update plan. ([b6675b4](https://github.com/pete-mcg/local-rag/commit/b6675b47154d67ea348b942587972d210f98a630))
* update plan. ([f786d24](https://github.com/pete-mcg/local-rag/commit/f786d2409281b92dd9910c57fa64a74ab041d1ad))
* update plan. ([d81a396](https://github.com/pete-mcg/local-rag/commit/d81a39682d6991e30e67ba6b1fd4c8b7cb31e099))
* update plan. ([ae94a9a](https://github.com/pete-mcg/local-rag/commit/ae94a9a23c577c29eebdc3b316245cf81c7534f9))
* update plan. ([2fbd95e](https://github.com/pete-mcg/local-rag/commit/2fbd95e622175eee41472d1a5f61e3469c039204))
* update plan. ([5e4cd4c](https://github.com/pete-mcg/local-rag/commit/5e4cd4c18557146b3fe07e69ea26c855c768948d))
* update plan. ([f9324d2](https://github.com/pete-mcg/local-rag/commit/f9324d2fcc05ab843de1d23c8a32c577ae286acd))
* update plan. ([9949f8b](https://github.com/pete-mcg/local-rag/commit/9949f8b44f631a1574b97cad7c4157845bd7b5d9))
* update plan. ([5177a41](https://github.com/pete-mcg/local-rag/commit/5177a418fb7c1b4bd802c3711f2867dd7a897e4c))
* update plan. ([d84c0f7](https://github.com/pete-mcg/local-rag/commit/d84c0f755f7fe14172d63320b7d4edd6d9aca486))
* update plan. ([4f60ca8](https://github.com/pete-mcg/local-rag/commit/4f60ca8f453020f939bdac86d9decb90e37cb349))
* update plan. ([a5d6aef](https://github.com/pete-mcg/local-rag/commit/a5d6aef63d2ac8312ebea62c0898cf41a7a0c70c))
* update plan. ([7e34fb2](https://github.com/pete-mcg/local-rag/commit/7e34fb2a6040434fb02ac5859e1aa33f29834d25))
* update plan. ([a5d42b0](https://github.com/pete-mcg/local-rag/commit/a5d42b0d44fefa927f45713adddac74d854168c5))
* update plan. ([c4e2f19](https://github.com/pete-mcg/local-rag/commit/c4e2f19ee0f0a67d1cd1a733e95e74f4706bcccc))
* update plan. ([ed820ff](https://github.com/pete-mcg/local-rag/commit/ed820ffc6de610d48c53fc75ab7b8172c06833eb))
* update plan. ([55ea75a](https://github.com/pete-mcg/local-rag/commit/55ea75a32ba8369bfb3fa6f618e75be9be3219b7))
* update plan. ([c85ffd0](https://github.com/pete-mcg/local-rag/commit/c85ffd00922f288d34db8a903b0d2221977245b7))
* update plan. ([0b59ba2](https://github.com/pete-mcg/local-rag/commit/0b59ba231c1a427822a202129756f0678e97e0dc))
* update plan. ([94539e2](https://github.com/pete-mcg/local-rag/commit/94539e268ec022b7e67eda292c0d3582167adfe6))
* update plan. ([6a24b9a](https://github.com/pete-mcg/local-rag/commit/6a24b9a75bfe2dc3e88778ff90a372c066849b5f))
* update plan. ([e19a2ef](https://github.com/pete-mcg/local-rag/commit/e19a2ef0ad712ee1a59866e1001c18eeee7dfd1e))
* update plan. ([44822e2](https://github.com/pete-mcg/local-rag/commit/44822e25dc1d7dab709129755d9ab1ffe0767968))
* update plan. ([f4beb27](https://github.com/pete-mcg/local-rag/commit/f4beb27d2f803d90e2fd4740adfb1e9960f5cd8b))
* update plan. ([e10645d](https://github.com/pete-mcg/local-rag/commit/e10645d5c6d579a0acca109409d0e49a9bef4e58))
* update plan. ([14e0b62](https://github.com/pete-mcg/local-rag/commit/14e0b622112e2136a3266cbd95bc2d9b3e595597))
* update plan. ([aa5634b](https://github.com/pete-mcg/local-rag/commit/aa5634b2381cc0985417298545099c8af3ebf98a))
* update plan. ([cf69dec](https://github.com/pete-mcg/local-rag/commit/cf69dec42a8b61e9d6156216b885dd702017cd5e))
* update plan. ([06cb9bb](https://github.com/pete-mcg/local-rag/commit/06cb9bb1bf608f877db29bbdd5f938f08bc26c31))
* update plan. ([099901e](https://github.com/pete-mcg/local-rag/commit/099901e30534abd7a942d3c0360717d511512286))
* update plan. ([612be88](https://github.com/pete-mcg/local-rag/commit/612be888935c46c22982a063e859e53df2046e1a))
* update plan. ([073b8e5](https://github.com/pete-mcg/local-rag/commit/073b8e5d572a8fe048e77bea71a7df1ca86014f9))
* update plan. ([8abb299](https://github.com/pete-mcg/local-rag/commit/8abb299c797276a379da93684e13dc496b0d434c))
* update plan. ([2c13a74](https://github.com/pete-mcg/local-rag/commit/2c13a747c7ee557ca0ca0b57598cd3c845ad2dbf))
* update plan. ([42dc36f](https://github.com/pete-mcg/local-rag/commit/42dc36f7a3c1fbf6f99ab814f6051ba43ef9950a))
* update plan. ([3dcb2d9](https://github.com/pete-mcg/local-rag/commit/3dcb2d9dd39d5a05912dacf8ec632d02c4efa07d))
* update plan. ([2a59d09](https://github.com/pete-mcg/local-rag/commit/2a59d09e51cb5f775c14878ae4c0ac646d977d25))
* update plan. ([55aaf23](https://github.com/pete-mcg/local-rag/commit/55aaf2312dae204e4b64caf8ad505a534ff6f969))
* update plan. ([60adddf](https://github.com/pete-mcg/local-rag/commit/60adddfd695bd00c15c91b6c394cf7eb56dc2f8f))
* update plan. ([43773c0](https://github.com/pete-mcg/local-rag/commit/43773c0c1fd6157d04ac9f506951a20f2b1a21ab))
* update plan. ([7268b92](https://github.com/pete-mcg/local-rag/commit/7268b92fd1abf5a1ec15f4e6d55ea2f0a6668bfc))
* update plan. ([6caf575](https://github.com/pete-mcg/local-rag/commit/6caf575089420b87b4877ea3cc6649d1c54e2fe5))
* update plan. ([b857c4e](https://github.com/pete-mcg/local-rag/commit/b857c4ea01db34ad0f43cf79c69f32a0f67048df))
* update plan. ([35d907b](https://github.com/pete-mcg/local-rag/commit/35d907b28ba1aacb2901f091c2b9172986329b11))
* update README. ([8a532bb](https://github.com/pete-mcg/local-rag/commit/8a532bb8b1b89648c0873916b232a5218bf38e79))
* update README.md ([c9af28d](https://github.com/pete-mcg/local-rag/commit/c9af28d638111cc276b0bb7f96e27f93ac842649))
* update skills. ([cb2f4c5](https://github.com/pete-mcg/local-rag/commit/cb2f4c5c20fa1c8f188469ea3e7961fd07c5b0ee))
* updating plan and skills. ([6e3e278](https://github.com/pete-mcg/local-rag/commit/6e3e278771b161fec63aa0be2319c936c029cd2d))


### Tests

* **e2e:** task T4.6 | add setup and error-state golden path. ([f256fbc](https://github.com/pete-mcg/local-rag/commit/f256fbcd10b2ea48f79dc902ba77fa083f240761))


### Maintenance

* adding .gitkeep ([0594395](https://github.com/pete-mcg/local-rag/commit/0594395ae540e9563c295c33e9e1f8b28c9b180d))
* adding docstrings. ([c3ddca4](https://github.com/pete-mcg/local-rag/commit/c3ddca45a927a895498d9f431f2ed4deb98203e3))
* adding naming conventions to ruff. ([6bba39b](https://github.com/pete-mcg/local-rag/commit/6bba39bffb91a464c5c6c9a761dd97f852035a3e))
* adding package.yml for publishing packages. ([9e42181](https://github.com/pete-mcg/local-rag/commit/9e42181e4ad3387d6fde37991fb5e5745a13778c))
* adding project scaffolding files. ([fdf1a73](https://github.com/pete-mcg/local-rag/commit/fdf1a7366674f48d0025c9aea9cb8bda6048a6c5))
* address ty recommendations. ([3c2a736](https://github.com/pete-mcg/local-rag/commit/3c2a73652c45fbf24f95b28f3c5b1241212d3400))
* enforce LF line endings. ([dd915b9](https://github.com/pete-mcg/local-rag/commit/dd915b923f7b5e432b503818830d00e710c2dfee))
* move conventions. ([5683c4c](https://github.com/pete-mcg/local-rag/commit/5683c4c2c7e8e22d15775c0ffaed8159ae5ca13a))
* remove sha- prefix from tag. ([9b99bfb](https://github.com/pete-mcg/local-rag/commit/9b99bfb52850e5182b3cf06d3d2430fe6696d995))
* resolve steiger issues. ([96bcfd1](https://github.com/pete-mcg/local-rag/commit/96bcfd1fa187b585213eee58b34a5f94c5bf1136))
* resolve ty errors. ([169f7f6](https://github.com/pete-mcg/local-rag/commit/169f7f6c0bc19dfa4d70ec1f7f01639bc108ea9e))
* setup deptry for backend. ([001366d](https://github.com/pete-mcg/local-rag/commit/001366db99ad2c96bc5c0e6777d3b635c116dbe3))
* setup import-linter. ([60011e2](https://github.com/pete-mcg/local-rag/commit/60011e2396140ad5151552bfd668406f11cd569f))
* setup steiger. ([daa7a58](https://github.com/pete-mcg/local-rag/commit/daa7a5878c77e6d06bb59eb822b508c829d1f38c))
* setup test coverage reporting. ([b1518b3](https://github.com/pete-mcg/local-rag/commit/b1518b354ce0ed4d99aa2ed7209f2a9e5403425b))
* setup ty python type checker. ([5dac71d](https://github.com/pete-mcg/local-rag/commit/5dac71d0171b995e2ffb0b7f79905377e7401ec6))
* single dockerfile. ([08a1144](https://github.com/pete-mcg/local-rag/commit/08a114477bbb6d9e7792bd180a169b1385cb9b12))
* sonar setup. ([d88e6de](https://github.com/pete-mcg/local-rag/commit/d88e6decee87a7c72e6b47faff9b602da888cb13))
* steiger modification. ([e45740c](https://github.com/pete-mcg/local-rag/commit/e45740cf4d3925a663bb7e3d5395268c141c1f95))
* update package versions. ([4e280d1](https://github.com/pete-mcg/local-rag/commit/4e280d130a47233de1c0c559565c131333569067))

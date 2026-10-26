-- Produced by unmodified git5e709ec on2026-10-26. Synthetic local evidence only.
BEGIN TRANSACTION;
CREATE TABLE artifacts (id TEXT PRIMARY KEY, body TEXT NOT NULL);
INSERT INTO "artifacts" VALUES('sha256:2ff4ebe3c6bce5062496971eace1c4b2426b2f3d772724367bbf84f8eced4cab','{"sources":[],"text":"baseline evidence"}');
CREATE TABLE effects (run TEXT NOT NULL REFERENCES runs(id), step INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('pending','complete')), PRIMARY KEY(run, step));
CREATE TABLE outbox (run TEXT NOT NULL REFERENCES runs(id), step INTEGER NOT NULL, artifact TEXT NOT NULL REFERENCES artifacts(id), text TEXT NOT NULL, PRIMARY KEY(run, step));
CREATE TABLE runs (id TEXT PRIMARY KEY, source_hash TEXT NOT NULL, version TEXT NOT NULL, adapter TEXT NOT NULL);
INSERT INTO "runs" VALUES('legacy','be5f31cb2c78ef6955665d48cd77834bc743c1566df9f881918a28fea1fd5272','0.1.0','extractive-stub-v1');
CREATE TABLE steps (run TEXT NOT NULL REFERENCES runs(id), step INTEGER NOT NULL, result TEXT NOT NULL, PRIMARY KEY(run, step));
INSERT INTO "steps" VALUES('legacy',0,'{"data":"sha256:2ff4ebe3c6bce5062496971eace1c4b2426b2f3d772724367bbf84f8eced4cab","type":"Artifact<Text>"}');
INSERT INTO "steps" VALUES('legacy',1,'{"data":null,"type":"Unit"}');
COMMIT;
PRAGMA user_version=1;

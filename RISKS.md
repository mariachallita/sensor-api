# Risks

| Risk | What could go wrong | How I fixed it or would fix it |
|---|---|---|
| Sensor ids containing `/` | R2 allows any 1-20 character `sensor_id`, so `"a/b"` is stored (201), but `GET /stats/a/b` and `GET /stats/a%2Fb` returned 404: that sensor could never get its stats (breaks R4). | **Fixed:** the route is now `/stats/{sensor_id:path}`, so the whole rest of the path, slashes included, is the sensor id. The spec is unchanged. |
| Old readings silently dropped | The store keeps only the newest 1000 readings (`MAX_READINGS`). After that, `GET /readings` and `/stats` no longer cover *all* readings as R3/R4 say, and nobody is told. | **Would fix:** decide with the spec owner: either write the cap into SPEC.md and tell clients when old data is dropped, or remove the cap and use a durable database with a retention policy. |
| In-memory storage | Data lives in the server process's memory: everything is lost on restart, and with more than one worker (`uvicorn --workers N`) each worker has its own store and id counter, giving duplicate ids and different answers per request. | **Would fix:** move readings to a shared store (e.g. SQLite/PostgreSQL with an auto-increment id); until then, document "run with a single worker only". |

// Independent, reproducible verification of printed TeX queries and corrections.
// Install @electric-sql/pglite@0.6.4 in a disposable copy of this project.
import {PGlite} from '@electric-sql/pglite';
import {readFile as rf} from 'node:fs/promises';
import assert from 'node:assert/strict';
const read=p=>rf(new URL('../'+p,import.meta.url),'utf8');
const db=new PGlite();await db.exec(await read('practice/schema.sql'));
console.log((await db.query('SELECT version() AS version')).rows[0].version);
const printed=async p=>[...(await read(p)).matchAll(/\\begin\{DBcode\}\s*([\s\S]*?)\s*\\end\{DBcode\}/g)].map(m=>m[1]);
const normal=x=>typeof x==='bigint'?Number(x):x instanceof Date?x.toISOString().slice(0,10):typeof x==='string'&&/^-?\d+(?:\.\d+)?$/.test(x)?Number(x):x;
let n=0;async function result(label,sql,expected){const got=(await db.query(sql)).rows.map(x=>Object.values(x).map(normal));assert.deepEqual(got,expected.map(x=>x.map(normal)),label);console.log('PASS',++n,label,JSON.stringify(got));}
async function fails(label,sql,code){await assert.rejects(db.exec(sql),e=>!code||e.code===code);console.log('PASS',++n,label,code||'expected error');}
const chapters=['07','08','09','10','11','13'], queries=[];for(const t of chapters)for(const s of await printed('topics/'+t+'.tex'))if(/^(SELECT|WITH)\b/.test(s))queries.push(s);for(const s of await printed('practice/answers.tex'))queries.push(s);
const expected=[ [['Ручка',110],['Книга',550],['Лампа',800]],[[101,1100],[103,800],[104,450]],[[1,2],[2,1],[3,0]],[['Вера']],[[1,0],[2,1],[3,1],[4,2]],[[1,101,1100,1],[1,102,300,2],[2,104,450,1]],[[30,12]],[[1,2,1400],[2,1,450],[3,0,0]],[[101,1100]],[[30,'Лампа']],[[1,102,'2026-03-02'],[2,104,'2026-03-03'],[3,null,null]] ];assert.equal(queries.length,11);
const ns=s=>s.replace(/\s+/g,' ').trim();const copied=JSON.parse(await read('tools/checks.json'));const standalone=ns((await read('practice/queries.sql')).replace(/^--.*$/gm,''));for(let i=0;i<11;i++){assert(copied.some(c=>ns(c.sql)===ns(queries[i])));assert(standalone.includes(ns(queries[i])), 'standalone query differs '+(i+1));await result('printed SELECT '+(i+1),queries[i],expected[i]);}
const dml=(await printed('topics/07.tex')).find(s=>s.startsWith('INSERT'));const cmds=dml.split(';').map(s=>s.trim()).filter(Boolean);assert.equal(cmds.length,3);await db.exec(cmds[0]);await result('DML-1 INSERT default',"SELECT stock,attrs FROM product WHERE product_id=40",[[0,{}]]);await db.exec(cmds[1]);await result('DML-2 UPDATE',"SELECT stock FROM product WHERE product_id=40",[[2]]);await db.exec(cmds[2]);await result('DML-3 DELETE',"SELECT count(*) FROM product WHERE product_id=40",[[0]]);await fails('DML-4 FK blocks DELETE FROM product',"DELETE FROM product",'23503');await result('DML-5 statement unchanged',"SELECT count(*) FROM product",[[3]]);
await result('GROUP-PK','SELECT product_id,name,count(*) FROM product GROUP BY product_id ORDER BY product_id',[[10,'Книга',1],[20,'Ручка',1],[30,'Лампа',1]]);
await db.exec('CREATE TABLE fd_probe(id integer UNIQUE NOT NULL, label text); INSERT INTO fd_probe VALUES(1,\'one\');');await fails('GROUP-UNIQUE','SELECT id,label,count(*) FROM fd_probe GROUP BY id','42803');await db.exec('ALTER TABLE fd_probe ADD PRIMARY KEY(id)');await result('GROUP-UNIQUE changed to PK','SELECT id,label,count(*) FROM fd_probe GROUP BY id',[[1,'one',1]]);
await result('aggregate empty input','SELECT count(*),sum(x) FROM (SELECT 1 AS x WHERE false)t',[[0,null]]);await result('grouped empty input','SELECT x,count(*) FROM (SELECT 1 AS x WHERE false)t GROUP BY x',[]);
// Deliberately wrong classification ONLY in a disposable demonstration.
await db.exec(`CREATE FUNCTION demo_bad_price(arg integer) RETURNS numeric LANGUAGE SQL IMMUTABLE AS $$SELECT price FROM product WHERE product_id=arg$$;
CREATE FUNCTION demo_stable_price(arg integer) RETURNS numeric LANGUAGE SQL STABLE AS $$SELECT price FROM product WHERE product_id=arg$$;
PREPARE volatility_example AS SELECT demo_bad_price(10) AS bad, demo_stable_price(10) AS good;`);
await result('VOLATILITY-BEFORE','EXECUTE volatility_example',[[550,550]]);await db.exec('UPDATE product SET price=600 WHERE product_id=10');await result('VOLATILITY-AFTER','EXECUTE volatility_example',[[550,600]]);await db.exec('DEALLOCATE volatility_example; DROP FUNCTION demo_bad_price(integer); DROP FUNCTION demo_stable_price(integer);');
await result('HAVING drops single empty group','SELECT COUNT(*) FROM (SELECT 1 WHERE FALSE) x HAVING COUNT(*) > 0',[]);
await result('HAVING keeps single empty group','SELECT COUNT(*) FROM (SELECT 1 WHERE FALSE) x HAVING COUNT(*) = 0',[[0]]);
await db.exec('CREATE TABLE fd_deferred(id integer PRIMARY KEY DEFERRABLE INITIALLY IMMEDIATE, label text);');
await fails('GROUP-DEFERRABLE','SELECT id,label,count(*) FROM fd_deferred GROUP BY id','42803');
await result('window frames','SELECT sum(v) over(order by id rows between unbounded preceding and current row) AS running,sum(v) over(order by id rows between 1 preceding and current row) AS moving FROM(values(1,100),(2,40),(3,60))x(id,v) ORDER BY id',[[100,100],[140,140],[200,100]]);
await result('rank ties','SELECT rank() over(order by v desc),dense_rank() over(order by v desc),row_number() over(order by v desc,id) FROM(values(1,100),(2,100),(3,80))x(id,v) ORDER BY id',[[1,1,1],[1,1,2],[3,2,3]]);
await db.exec('UPDATE category SET parent_id=4 WHERE id=1');await result('recursive cycle',queries[4],expected[4]);
await db.exec('CREATE TABLE mv_probe(id integer PRIMARY KEY);INSERT INTO mv_probe VALUES(1);CREATE VIEW v_probe AS SELECT * FROM mv_probe;CREATE MATERIALIZED VIEW m_probe AS SELECT * FROM mv_probe;');
await result('VIEW/MV unchanged equal','SELECT (SELECT count(*) FROM v_probe) AS v,(SELECT count(*) FROM m_probe) AS m',[[1,1]]);await db.exec('INSERT INTO mv_probe VALUES(2)');await result('VIEW/MV after new data','SELECT (SELECT count(*) FROM v_probe) AS v,(SELECT count(*) FROM m_probe) AS m',[[2,1]]);await fails('REFRESH CONCURRENTLY lacks unique index','REFRESH MATERIALIZED VIEW CONCURRENTLY m_probe','55000');await db.exec('CREATE UNIQUE INDEX ON m_probe(id); REFRESH MATERIALIZED VIEW CONCURRENTLY m_probe');await result('VIEW/MV after refresh','SELECT (SELECT count(*) FROM v_probe) AS v,(SELECT count(*) FROM m_probe) AS m',[[2,2]]);
await db.exec('CREATE TABLE nul_probe(a integer CHECK(a>0)); INSERT INTO nul_probe VALUES(NULL);');await result('CHECK accepts UNKNOWN','SELECT a FROM nul_probe',[[null]]);
await result('JSONB operators',`SELECT '{"z":2,"z":3}'::jsonb->>'z' AS last_val,'["abc"]'::jsonb ? 'abc' AS top_array,'{"n":{"k":1}}'::jsonb ? 'k' AS nested, ('{}'::jsonb->>'power')::integer AS missing`,[[3,true,false,null]]);await result('JSONB primitive string and top-level only',`SELECT '"abc"'::jsonb ? 'abc' AS primitive, '{"x":"abc"}'::jsonb ? 'abc' AS object_value`,[[true,false]]);await fails('bad JSONB conversion',`SELECT ('{"power":"wrong"}'::jsonb->>'power')::integer`,'22P02');
await db.exec('BEGIN; INSERT INTO mv_probe VALUES(3); SAVEPOINT t; INSERT INTO mv_probe VALUES(4); ROLLBACK TO t;COMMIT');await result('savepoint','SELECT id FROM mv_probe ORDER BY id',[[1],[2],[3]]);
const plan=(await db.query("EXPLAIN (COSTS OFF) SELECT order_id FROM orders WHERE status='PAID' ORDER BY order_id")).rows.map(x=>x['QUERY PLAN']).join('|');assert(plan.includes('Seq Scan on orders')&&plan.includes('Sort'));console.log('PASS',++n,'measured school-fixture plan',plan);

// Complete FK actions and trigger event types required by official questions 6 and 17.
await db.exec('CREATE TABLE fkparent(id integer PRIMARY KEY); INSERT INTO fkparent VALUES (1),(2); CREATE TABLE fkdefault(parent_id integer DEFAULT 1 REFERENCES fkparent ON DELETE SET DEFAULT); INSERT INTO fkdefault VALUES (2); DELETE FROM fkparent WHERE id=2;');
await result('SET DEFAULT valid FK','SELECT parent_id FROM fkdefault',[[1]]);
await fails('SET DEFAULT cannot break FK','DELETE FROM fkparent WHERE id=1','23503');
await db.exec(`CREATE TABLE trunc_probe(x integer); CREATE TABLE trunc_audit(n integer);
CREATE FUNCTION mark_trunc() RETURNS trigger LANGUAGE plpgsql AS $$BEGIN INSERT INTO trunc_audit VALUES (1); RETURN NULL; END$$;
CREATE TRIGGER log_trunc AFTER TRUNCATE ON trunc_probe FOR EACH STATEMENT EXECUTE FUNCTION mark_trunc(); INSERT INTO trunc_probe VALUES(1),(2); TRUNCATE trunc_probe;`);
await result('TRUNCATE STATEMENT fires once','SELECT count(*) FROM trunc_audit',[[1]]);
await fails('TRUNCATE ROW unsupported','CREATE TRIGGER bad_trunc AFTER TRUNCATE ON trunc_probe FOR EACH ROW EXECUTE FUNCTION mark_trunc()','0A000');
await db.close();console.log('TOTAL',n);

// Run from the project directory: npm install --no-save @electric-sql/pglite && node tools/verify.mjs
// DB guide uses the PostgreSQL engine compiled to WASM, not SQLite.
import {PGlite} from '@electric-sql/pglite';
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
const read=p=>fs.readFile(new URL('../'+p,import.meta.url),'utf8');
const db=new PGlite(), fixture=await read('practice/schema.sql');
const sources=JSON.parse(await read('tools/checks.json'));
const extra=JSON.parse(await read('tools/extra_checks.json'));
await db.exec(fixture);
const version=await db.query('SELECT version() AS v');
console.log(version.rows[0].v);
const vals=a=>a.rows.map(row=>Object.values(row).map(x=>x instanceof Date?x.toISOString().slice(0,10):typeof x==='bigint'?Number(x):x));
const normalized=a=>a.map(row=>row.map(x=>typeof x==='string' && /^-?\d+(?:\.\d+)?$/.test(x)?Number(x):x));
async function verify(c){const rows=normalized(vals(await db.query(c.sql)));assert.deepEqual(rows,normalized(c.expected),c.label);console.log('PASS',c.label,JSON.stringify(rows));}
for(const c of sources) await verify(c);
await db.exec(extra.createProcedure+" CALL add_stock(30, 2);"); await verify({label:'Процедура',sql:'SELECT stock FROM product WHERE product_id=30',expected:[[3]]});
await assert.rejects(db.exec('CALL add_stock(30, -1)')); await assert.rejects(db.exec('CALL add_stock(-99, 3)'));
await db.exec(extra.createTrigger);
await db.exec('BEGIN; UPDATE product SET price = 600 WHERE product_id = 10;');
await verify({label:'AFTER триггер',sql:'SELECT product_id,old_price,new_price FROM price_log',expected:[[10,550,600]]});
await db.exec('ROLLBACK;');
await verify({label:'Откат журнала',sql:'SELECT count(*) FROM price_log',expected:[[0]]});
await db.exec('UPDATE product SET price=price WHERE product_id=10;');
await verify({label:'Старая цена равна новой',sql:'SELECT count(*) FROM price_log',expected:[[0]]});
await db.exec(extra.createIndex);
await db.exec('UPDATE product SET stock=1 WHERE product_id=30;');
await verify({label:'Успешное атомарное списание',sql:extra.stock,expected:[[30,0]]});
await verify({label:'Повторная попытка без остатка',sql:extra.stock,expected:[]});
await db.exec("INSERT INTO orders VALUES (105,2,DATE '2026-03-03','PAID');");
await verify({label:'А1: оплаченный заказ без позиций',sql:sources.find(x=>x.label.startsWith('А1')).sql,expected:[[1,2,1400],[2,2,450],[3,0,0]]});
await verify({label:'Б2: одинаковые даты',sql:sources.find(x=>x.label.startsWith('Б2')).sql,expected:[[1,102,'2026-03-02'],[2,105,'2026-03-03'],[3,null,null]]});
await db.exec("INSERT INTO product VALUES (40,'Тетрадь',25,20,'{}');");
await verify({label:'Б1: товар без позиций',sql:sources.find(x=>x.label.startsWith('Б1')).sql,expected:[[30,'Лампа'],[40,'Тетрадь']]});
await verify({label:'Трёхзначная логика',sql:'SELECT (3 NOT IN (1, NULL)) IS NULL',expected:[[true]]});
await db.exec('CREATE SCHEMA ddl_test; SET search_path TO ddl_test;'+extra.productDDL+'CREATE TABLE orders(order_id integer PRIMARY KEY);'+extra.lineDDL);
console.log('PASS DDL examples');
await db.close();

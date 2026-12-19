// Cliente MCP do próprio REA. A lista de operações é fixa e somente estática.
import { existsSync } from "node:fs";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { pathToFileURL, fileURLToPath } from "node:url";
import { join, dirname, resolve, delimiter } from "node:path";

const base = dirname(fileURLToPath(import.meta.url));
const root = resolve(process.env.REA_ROOT || join(base, "node_modules/rea-agents"));
const reaPkg = join(root, "package.json");
if (!existsSync(reaPkg)) {
  console.error("ERR_MODULE_NOT_FOUND: pacote rea-agents ausente; instale com npm ci --ignore-scripts --no-audit --no-fund.");
  process.exit(1);
}
const require = createRequire(reaPkg);
function sdkPath(name) {
  for (const dir of [join(root, "node_modules/@modelcontextprotocol/client/dist"),
                     join(base, "node_modules/@modelcontextprotocol/client/dist")]) {
    const candidate = join(dir, name);
    if (existsSync(candidate)) return candidate;
  }
  console.error("ERR_MODULE_NOT_FOUND: cliente MCP (@modelcontextprotocol/client) não encontrado na árvore do REA.");
  process.exit(1);
}
const sdk = name => import(pathToFileURL(sdkPath(name)));
const { Client } = await sdk("index.mjs");
const { StdioClientTransport } = await sdk("stdio.mjs");
const dest = resolve(process.argv[2]);
const q = JSON.parse(await readFile(join(dest, "pedido.json"), "utf8"));
const tmp = join(base, "tmp");
await mkdir(tmp,{recursive:true});
const env = {TEMP:tmp,TMP:tmp,TMPDIR:tmp};
for (const key of ["HOME","USERPROFILE","SystemRoot","APPDATA","LOCALAPPDATA","JAVA_HOME","GHIDRA_INSTALL_DIR"]) {
  if (process.env[key]) env[key] = process.env[key];
}
const paths = [dirname(process.execPath)];
if (env.JAVA_HOME) paths.push(join(env.JAVA_HOME,"bin"));
if (env.SystemRoot) paths.push(join(env.SystemRoot,"System32"));
env.PATH = paths.join(delimiter);
const jar = process.env.REA_JADX_MCP_JAR || join(base,"tools","jadx-headless-mcp-0.8.0-all.jar");
try {
  const digest = createHash("sha256").update(await readFile(jar)).digest("hex");
  if (digest !== "4b9a01c23845c123c217840182d2b5f2c26a7ca20dec3d08810b310fc80a2372")
    throw new Error("SHA-256 do JADX não confere");
  env.REA_JADX_MCP_JAR = jar;
  env.REA_JADX_OPERATION_TIMEOUT_MS = "360000";
} catch (e) { if (e.code !== "ENOENT") throw e; }

const client = new Client({name:"reverce-all-tec", version:"1.0.0"});
const transport = new StdioClientTransport({command:process.execPath, args:[join(root,"scripts","rea.mjs"),"mcp"], cwd:base, env, stderr:"pipe"});
let childErr = "";
transport.stderr?.on("data", chunk => { if (childErr.length < 4096) childErr += chunk.toString("utf8"); });
const save = (file, value) => writeFile(join(dest,file+".json"), JSON.stringify(value), {flag:"wx"});
// Segundo leitor de sintaxe para os trechos web. Não resolve imports nem executa o código.
async function syntax() {
  const babel = require("@babel/parser");
  const files = {};
  for (const file of q.fontes) {
    if (!/^fonte_[0-9]{3}\.[cm]?js$/.test(file)) throw new Error("Nome local inesperado");
    const bytes = await readFile(join(q.arquivoJS,file));
    const info = files[file] = {sha256:createHash("sha256").update(bytes).digest("hex")};
    try {
      const ast = babel.parse(bytes.toString("utf8"), {sourceType:"unambiguous",attachComment:false});
      const types = ast.program.body.map(x=>x.type);
      Object.assign(info,{ok:true,tipo:ast.program.sourceType,declaracoes:types.length,
        imports:types.filter(t=>t==="ImportDeclaration").length,
        exports:types.filter(t=>t.startsWith("Export")).length});
    } catch (e) {
      if (!(e instanceof SyntaxError)) throw e;
      Object.assign(info, {ok:false,motivo:e.reasonCode,linha:e.loc?.line,coluna:e.loc?.column});
      // Alguns exportadores inserem espaços em ?. e ??. Hipótese apenas em memória.
      // Só tenta no ponto rejeitado. A fonte original continua sendo a única entrada do REA.
      let candidate = bytes.toString("utf8"), error = e;
      if (bytes.length > 256*1024) continue;
      for(let i=1; i<=32; i++) {
        if (error.reasonCode!=="UnexpectedToken" || !Number.isInteger(error.pos)) break;
        const left = candidate.slice(0,error.pos);
        const right = candidate.slice(error.pos);
        if (!/\?[ \t]+$/.test(left) || !/^[?.]/.test(right)) break;
        candidate = left.trimEnd()+right;
        try {
          const tree = babel.parse(candidate,{sourceType:"unambiguous",attachComment:false});
          info.hipotese = {espacos_retirados:i,declaracoes:tree.program.body.length,
            sha256:createHash("sha256").update(candidate).digest("hex")};
          break;
        } catch (err) {
          if (!(err instanceof SyntaxError)) throw err;
          error = err;
        }
      }
    }
  }
  await save("sintaxe",{versao:require("@babel/parser/package.json").version,files});
}
async function call(name, args) {
  const r = await client.callTool({name,arguments:args}, {timeout:450000});
  const item = r.structuredContent || r.content;
  if (r.isError || !r.structuredContent) {
    await save("erro-"+name,item);
    throw new Error(name+" sem resultado válido, consulte erro-"+name+".json");
  }
  if (name !== "binary_session" && name !== "export_evidence_bundle") await save(name, item);
  return item;
}
let opened = false;
try {
  await client.connect(transport);
  const {result:s} = await call("binary_session", {refresh_candidates:true});
  const providers = Object.fromEntries(["inspect_managed_artifact","inspect_android_package",
    "analyze_javascript_application","inspect_artifact","inspect_model_artifact"].map(name=>{
    const g = s.tool_availability.groups.find(x=>x.names.includes(name));
    return [name, g?.available ?? false];
  }));
  const tools = {rea:s.server_identity.package.version,skill:s.server_identity.skill.expected_version,
    ghidra:s.analysis_provider_candidates.find(p=>p.provider.id==="ghidra")?.availability.status,
    java:env.JAVA_HOME, catalogo:s.server_identity.catalog.counts.mcp_tools, providers};
  await save("ambiente",tools);
  const path=q.path;
  async function retained(name, args) {
    await call(name,{...args,detail:"summary"});
    await call("export_evidence_bundle",{path:join(dest,"evidencias.rea")});
  }
  switch(q.tipo) {
    case "diagnostico": console.log(JSON.stringify(tools)); break;
    case "nativo": {
      const r = await call("open_binary",{path,provider_id:"ghidra"});
      opened=true;
      if(r.result.sha256 !== q.sha256) throw new Error("Executável mudou na abertura");
      const e = await call("procedure_pseudo_code",{procedure:q.procedimento,detail:"complete"});
      if(!e.normalized_result?.trim()) throw new Error("Procedimento sem pseudocódigo");
      break;
    }
    case "dotnet": await retained("inspect_managed_artifact",{path}); break;
    case "android": await call("inspect_android_package",{path,detail:"complete"}); break;
    case "modelo": await retained("inspect_model_artifact",{path,hash:"full"}); break;
    case "electron":
    case "site":
      if(q.tipo==="site" && q.fontes.length) await syntax();
      if(q.fontes.length) await retained("analyze_javascript_application",{
        input_path:q.arquivoJS,format:q.tipo==="electron"?"asar":"directory",source_paths:q.fontes,
        semantic_analysis:"structure-only",analysis_timeout_ms:90000});
      else await retained("inspect_artifact",{path});
      break;
    case "zip": await retained("inspect_artifact",{path}); break;
    default: throw new Error("Tipo fora do escopo");
  }
} catch (err) {
  if (childErr.trim()) console.error(childErr.trim());
  throw err;
} finally {
  try { if(opened) await call("close_binary",{}); }
  finally { await client.close(); }
}

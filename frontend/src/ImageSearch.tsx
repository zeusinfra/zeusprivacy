import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Image as ImageIcon, LockKeyhole, Search, Shield, Trash2, Upload, X } from "lucide-react";
import { api } from "./services/api";

function Badge({ children, tone = "neutral" }: { children: any; tone?: string }) {
  return <span className={`badge badge-${tone.toLowerCase()}`}>{children}</span>;
}

function statusLabel(value: string) {
  const labels: Record<string, string> = {
    COMPLETED: "Concluído",
    COMPLETED_WITH_WARNINGS: "Concluído com avisos",
    REQUIRES_CONFIGURATION: "Configuração necessária",
    MANUAL_REQUIRED: "Ação manual necessária",
    REQUIRES_REVIEW: "Requer revisão",
    FALSE_POSITIVE: "Falso positivo",
    REMOVAL_REQUESTED: "Remoção registrada",
    REMOVED: "Removido",
  };
  return labels[value] || value;
}

export default function ImageSearch({ clients, sources, onReview, onRemoval }: any) {
  const [clientId, setClientId] = useState<number>(clients[0]?.id || 0);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [corpusRole, setCorpusRole] = useState("QUERY");
  const [sourceUrl, setSourceUrl] = useState("");
  const [sourceTitle, setSourceTitle] = useState("");
  const [asset, setAsset] = useState<any>(null);
  const [localMatches, setLocalMatches] = useState<any[]>([]);
  const [runs, setRuns] = useState<any[]>([]);
  const [findings, setFindings] = useState<any[]>([]);
  const [selectedSourceIds, setSelectedSourceIds] = useState<number[]>([]);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{ type: string; text: string } | null>(null);

  const imageSources = useMemo(() => sources.filter((source: any) => source.category === "IMAGE_SEARCH"), [sources]);
  useEffect(() => {
    if (!clientId && clients[0]) setClientId(clients[0].id);
  }, [clients, clientId]);
  useEffect(() => {
    setSelectedSourceIds(imageSources.map((source: any) => source.id));
  }, [imageSources.length]);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  function chooseFile(next: File | null) {
    if (preview) URL.revokeObjectURL(preview);
    setFile(next);
    setAsset(null);
    setRuns([]);
    setFindings([]);
    setLocalMatches([]);
    setPreview(next ? URL.createObjectURL(next) : "");
    setNotice(null);
  }

  async function upload() {
    if (!file || !clientId) return setNotice({ type: "error", text: "Selecione uma cliente e uma imagem." });
    setBusy(true);
    try {
      const result = await api.uploadImage(clientId, file, undefined, corpusRole, sourceUrl, sourceTitle);
      setAsset(result);
      setLocalMatches([]);
      setNotice({ type: "success", text: `Imagem armazenada no corpus local como ${corpusRole === "REFERENCE" ? "referência" : "consulta"}, sem metadados EXIF.` });
    } catch (error: any) {
      setNotice({ type: "error", text: error.message });
    } finally { setBusy(false); }
  }

  async function compareLocal() {
    if (!asset) return setNotice({ type: "error", text: "Envie a imagem antes de comparar." });
    setBusy(true);
    try {
      const result: any = await api.localImageMatches(asset.id);
      setLocalMatches(result.matches || []);
      setNotice({ type: result.matches?.length ? "success" : "info", text: result.matches?.length ? `${result.matches.length} correspondência(s) encontrada(s) no corpus local.` : "Nenhuma correspondência técnica encontrada no corpus local." });
    } catch (error: any) {
      setNotice({ type: "error", text: error.message });
    } finally { setBusy(false); }
  }

  async function search() {
    if (!asset) return setNotice({ type: "error", text: "Envie a imagem antes de iniciar a busca." });
    if (!selectedSourceIds.length) return setNotice({ type: "error", text: "Selecione pelo menos uma fonte." });
    if (!window.confirm("Confirme que a titular autorizou a consulta desta imagem em fontes externas públicas. O resultado será apenas candidato.")) return;
    const faceseekSource = imageSources.find((source: any) => source.slug === "faceseek-face-search" && selectedSourceIds.includes(source.id));
    if (faceseekSource && !asset.source_url) return setNotice({ type: "error", text: "O FaceSeek aceita apenas uma URL HTTPS pública autorizada. Cadastre a imagem como referência pública; arquivos locais não são enviados ao provedor." });
    if (faceseekSource && !window.confirm("Confirme novamente: a URL pública desta imagem será enviada ao FaceSeek, um provedor externo de busca facial com credencial e cobrança próprias. O ZEUS registrará apenas candidatos para revisão humana.")) return;
    setBusy(true);
    try {
      const result: any = await api.searchImage(asset.id, selectedSourceIds, true, Boolean(faceseekSource));
      const [searchRuns, imageFindings] = await Promise.all([api.imageSearches(asset.id), api.imageFindings(asset.id)]);
      setRuns(searchRuns as any[]);
      setFindings(imageFindings as any[]);
      setNotice({ type: result.findings_count ? "success" : "info", text: result.findings_count ? `${result.findings_count} candidato(s) público(s) registrado(s) para revisão.` : "Nenhuma correspondência pública retornada pelas fontes consultadas." });
    } catch (error: any) {
      setNotice({ type: "error", text: error.message });
    } finally { setBusy(false); }
  }

  function toggleSource(id: number) {
    setSelectedSourceIds(current => current.includes(id) ? current.filter(item => item !== id) : [...current, id]);
  }

  return <>
    <div className="page-header"><div><div className="eyebrow">Descoberta visual autorizada</div><h1>Busca reversa de imagens</h1><p>Encontre referências públicas da foto sem confirmar automaticamente a identidade da pessoa.</p></div><div className="header-chip"><LockKeyhole size={15} /> Local-first</div></div>
    <div className="callout warning"><AlertTriangle size={18} /><div><b>Limite de segurança</b><p>O ZEUS não acessa perfis privados, não executa login, não contorna CAPTCHA/2FA e não trata semelhança facial como confirmação. PimEyes, Google Lens e ClientsOSINT permanecem em fluxo manual até existir API oficial validada.</p></div></div>
    <section className="image-search-layout">
      <div className="panel image-upload-panel">
        <div className="panel-heading"><div><h2>1. Imagem autorizada</h2><p>Use somente foto fornecida pela titular ou com autorização documentada.</p></div><ImageIcon size={20} className="muted" /></div>
        <label className="field-label">Cliente<select value={clientId} onChange={event => setClientId(Number(event.target.value))}>{clients.map((client: any) => <option key={client.id} value={client.id}>{client.name}</option>)}</select></label>
        <label className="field-label">Uso no corpus<select value={corpusRole} onChange={event => setCorpusRole(event.target.value)}><option value="QUERY">Imagem de consulta</option><option value="REFERENCE">Referência pública autorizada</option></select></label>
        {corpusRole === "REFERENCE" && <><label className="field-label">URL pública de origem<input value={sourceUrl} onChange={event => setSourceUrl(event.target.value)} placeholder="https://..." /></label><label className="field-label">Título da referência<input value={sourceTitle} onChange={event => setSourceTitle(event.target.value)} placeholder="Ex.: captura autorizada" /></label></>}
        <label className="dropzone"><Upload size={24} /><span>{file ? file.name : "Escolher JPEG, PNG ou WebP"}</span><small>Máximo local: 10 MB. Metadados EXIF são removidos.</small><input type="file" accept="image/jpeg,image/png,image/webp" onChange={event => chooseFile(event.target.files?.[0] || null)} /></label>
        {preview && <img className="image-preview" src={preview} alt="Pré-visualização local da imagem selecionada" />}
        <div className="form-hint"><Shield size={14} /> Hash SHA-256 e arquivo ficam no computador local; o hash não identifica a pessoa.</div>
        <button className="primary full-button" disabled={!file || busy} onClick={upload}><Upload size={16} /> {busy ? "Processando…" : asset ? "Imagem enviada" : "Armazenar localmente"}</button>
        <button className="secondary full-button" disabled={!asset || busy} onClick={compareLocal}><Shield size={16} /> Comparar com corpus local</button>
        {asset && <div className="asset-summary"><CheckCircle2 size={15} /><span><b>Ativo #{asset.id}</b><small>{asset.file_size} bytes · retenção até {new Date(asset.retention_until).toLocaleDateString("pt-BR")}</small></span></div>}
      </div>
      <div className="panel image-source-panel">
        <div className="panel-heading"><div><h2>2. Fontes permitidas</h2><p>Apenas APIs oficiais ou procedimentos manuais explicitamente identificados.</p></div><Search size={20} className="muted" /></div>
        <div className="image-source-list">{imageSources.map((source: any) => <label className="image-source-option" key={source.id}><input type="checkbox" checked={selectedSourceIds.includes(source.id)} onChange={() => toggleSource(source.id)} /><span><b>{source.name}</b><small>{source.status === "REQUIRES_CONFIGURATION" ? "API oficial — configurar credencial" : source.automation_supported === "manual" ? "Manual — sem automação" : "API oficial"}</small></span><Badge tone={source.automation_supported === "manual" ? "warning" : source.status === "REQUIRES_CONFIGURATION" ? "info" : "success"}>{source.automation_supported === "manual" ? "Manual" : source.status === "REQUIRES_CONFIGURATION" ? "Configurar" : "Ativa"}</Badge></label>)}</div>
        {imageSources.some((source: any) => source.slug === "faceseek-face-search" && selectedSourceIds.includes(source.id)) && <div className="callout warning compact"><AlertTriangle size={16} /><div><b>FaceSeek: transferência externa condicionada</b><p>Somente a URL HTTPS pública autorizada será enviada após uma segunda confirmação. A foto local não é carregada e uma correspondência nunca confirma identidade.</p></div></div>}
        <button className="primary full-button" disabled={!asset || busy} onClick={search}><Search size={16} /> {busy ? "Consultando…" : "Buscar referências públicas"}</button>
        <p className="form-hint">A confirmação acima cria apenas candidatos. A revisão em “Exposições” ou “Revisão de candidatos” é obrigatória.</p>
      </div>
    </section>
    {notice && <div className={`toast inline-toast ${notice.type}`}>{notice.type === "error" ? <AlertTriangle size={16} /> : <CheckCircle2 size={16} />} {notice.text}<button onClick={() => setNotice(null)}><X size={14} /></button></div>}
    {localMatches.length > 0 && <section className="panel image-runs-panel"><div className="panel-heading"><div><h2>Similaridade local</h2><p>Comparação de hashes contra {localMatches.length} ativo(s) autorizado(s), sem confirmação de identidade.</p></div><Badge tone="info">Corpus local</Badge></div><div className="image-run-grid">{localMatches.map((match: any) => <div className="image-run-card" key={match.asset_id}><b>Ativo #{match.asset_id} · {match.original_name}</b><Badge tone={match.classification === "EXACT_DUPLICATE" ? "success" : match.similarity_percent >= 85 ? "success" : "warning"}>{match.similarity_percent}% semelhante</Badge><Badge tone="neutral">{match.classification}</Badge><span>{match.corpus_role === "REFERENCE" ? "Referência" : "Consulta"}</span>{match.source_url && <a className="candidate-link" href={match.source_url} target="_blank" rel="noreferrer"><Search size={14} /> Abrir origem pública</a>}<small>{match.message}</small><small>Score: global 30% · regiões 30% · forma 20% · cor 10% · consistência 10%</small></div>)}</div></section>}
    {runs.length > 0 && <section className="panel image-runs-panel"><div className="panel-heading"><div><h2>Execuções</h2><p>As fontes manuais não foram acessadas automaticamente.</p></div></div><div className="image-run-grid">{runs.map((run: any) => <div className="image-run-card" key={run.id}><b>{run.source_name}</b><Badge tone={run.status === "COMPLETED" ? "success" : "warning"}>{statusLabel(run.status)}</Badge><span>{run.findings_count} candidato(s)</span>{run.error_message && <small>{run.error_message}</small>}</div>)}</div></section>}
    <section className="panel image-findings-panel"><div className="panel-heading"><div><h2>Correspondências para confirmação</h2><p>{findings.length} candidato(s). Nenhum resultado é confirmação automática.</p></div><Badge tone="warning">Revisão obrigatória</Badge></div>{findings.length ? <div className="candidate-grid">{findings.map((item: any) => <article className="candidate-card" key={item.id}><div className="candidate-top"><Badge tone={item.review_decision === "MINE" ? "success" : item.review_decision ? "info" : "warning"}>{item.review_decision || "Aguardando decisão"}</Badge><Badge tone="neutral">{item.match_type || "Imagem"}</Badge></div><h3>{item.title}</h3><p className="candidate-source">{item.source_name} · confiança técnica {Math.round(item.confidence * 100)}%</p><p>{item.description}</p><a className="candidate-link" href={item.url} target="_blank" rel="noreferrer"><Search size={14} /> Abrir referência pública</a><div className="candidate-actions"><button className={item.review_decision === "MINE" ? "primary" : "secondary"} onClick={() => onReview(item.id, "MINE")}>É dela</button><button className={item.review_decision === "NOT_MINE" ? "primary" : "secondary"} onClick={() => onReview(item.id, "NOT_MINE")}>Não é dela</button><button className={item.review_decision === "UNSURE" ? "primary" : "secondary"} onClick={() => onReview(item.id, "UNSURE")}>Incerto</button>{item.review_decision === "MINE" && item.status !== "REMOVAL_REQUESTED" && item.status !== "REMOVED" && <button className="danger-button" onClick={() => onRemoval(item)}><Trash2 size={14} /> Abrir exclusão oficial</button>}</div></article>)}</div> : <div className="empty"><ImageIcon size={28} /><span>Envie uma foto e inicie uma busca para gerar candidatos.</span></div>}</section>
  </>;
}

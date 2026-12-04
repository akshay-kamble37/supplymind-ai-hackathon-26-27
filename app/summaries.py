"""Deterministic summaries of recorded evidence, not generated model claims."""
MESSAGES={
 'en':'Analysis completed. Tools completed: {steps}. Document evidence: {docs}. No external business actions were performed. Review the evidence before requesting approval.',
 'hi':'विश्लेषण पूरा हुआ। पूरे किए गए टूल: {steps}। दस्तावेज़ साक्ष्य: {docs}। कोई बाहरी व्यावसायिक कार्रवाई नहीं की गई। अनुमोदन से पहले साक्ष्य की समीक्षा करें।',
 'mr':'विश्लेषण पूर्ण झाले. पूर्ण केलेली साधने: {steps}. दस्तऐवज पुरावे: {docs}. कोणतीही बाह्य व्यावसायिक कारवाई केलेली नाही. मंजुरीपूर्वी पुरावे तपासा.'
}
def summary(locale,events,documents):
    used=locale if locale in MESSAGES else 'en'
    facts=[]
    keys={'detect_stock_shortage':('shortage',),'check_stock_availability':('available','requested'),'optimize_procurement':('demand','available_allocated','shortage','unmet','procurement_cost_paise','estimated_ready_days','solver_status'),'validate_budget':('within_budget','demand_fulfilled','procurement_cost_paise','budget_available_paise')}
    for e in events:
        if e['tool'] in keys:
            facts.append({'tool':e['tool'],'trace_id':e['trace_id'],'values':{k:e['result'][k] for k in keys[e['tool']] if k in e['result']}})
    return {'language':used,'requested_language':locale,'fallback':used!=locale,'text':MESSAGES[used].format(steps=len(events),docs=len(documents)),'facts':facts,'document_citations':[{'document_id':d['document_id'],'sequence':d['sequence'],'title':d['title']} for d in documents],'mode':'deterministic_evidence_summary'}

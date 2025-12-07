import { useState, useEffect } from 'react';
import axios from 'axios';
import { Bot, Gavel, ShoppingCart, Search, Check, AlertCircle, Gift, Loader2, Play } from 'lucide-react';
import clsx from 'clsx';

// Types
interface Recipient {
  name: string;
  age: number;
  relation: string;
  interests: string[];
  budget: number;
  additional_details?: string;
}

interface Suggestion {
  model_name: string;
  search_term: string;
  reasoning: string;
  estimated_price: number;
  thought_process: string;
  elevator_pitch: string;
  url?: string;
  image_url?: string;
}

interface Product {
  title: string;
  price: number;
  url: string;
  rating: string;
}

interface JudgeResult {
  winner_model: string;
  winner_idea: Suggestion;
  judge_reasoning: string;
}

const API_BASE = 'http://localhost:8000/api';

function App() {
  // State
  const [recipients, setRecipients] = useState<Recipient[]>([]);
  const [selectedRecipient, setSelectedRecipient] = useState<Recipient | null>(null);
  
  const [loadingStep, setLoadingStep] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState<Record<string, Suggestion | null> | null>(null);
  const [judgeResult, setJudgeResult] = useState<JudgeResult | null>(null);
  const [searchResults, setSearchResults] = useState<Product[] | null>(null);
  const [buyStatus, setBuyStatus] = useState<string | null>(null);

  // Load Recipients on mount
  useEffect(() => {
    axios.get(`${API_BASE}/recipients`)
      .then(res => setRecipients(res.data))
      .catch(err => console.error(err));
  }, []);

  const handleDeliberate = async () => {
    if (!selectedRecipient) return;
    setLoadingStep('deliberating');
    setSuggestions(null); // Reset
    setJudgeResult(null);
    setSearchResults(null);
    setBuyStatus(null);
    
    try {
      // 1. Get Models
      const modelsRes = await axios.get<string[]>(`${API_BASE}/models`);
      const models = modelsRes.data;
      
      // 2. Initialize State with placeholders (null)
      const initialState: Record<string, Suggestion | null> = {};
      models.forEach(m => initialState[m] = null);
      setSuggestions(initialState);
      
      // 3. Fire parallel requests
      const requests = models.map(model => 
        axios.post(`${API_BASE}/council/ask_one?model_name=${encodeURIComponent(model)}`, selectedRecipient)
          .then(res => {
             setSuggestions(prev => prev ? ({
               ...prev,
               [model]: res.data
             }) : prev);
          })
          .catch(e => {
             console.error(`Error from ${model}`, e);
          })
      );
      
      await Promise.all(requests);
      
    } catch (e) {
      console.error(e);
      alert("Error contacting AI Council");
    } finally {
      setLoadingStep(null);
    }
  };

  const handleJudge = async () => {
    if (!selectedRecipient || !suggestions) return;
    
    // Filter out null suggestions (failed or loading)
    const validSuggestions: Record<string, Suggestion> = {};
    Object.entries(suggestions).forEach(([k, v]) => {
      if (v) validSuggestions[k] = v;
    });

    if (Object.keys(validSuggestions).length === 0) {
      alert("No valid suggestions to judge!");
      return;
    }

    setLoadingStep('judging');
    
    try {
      const res = await axios.post(`${API_BASE}/council/judge`, {
        recipient: selectedRecipient,
        suggestions: validSuggestions
      });
      setJudgeResult(res.data);
    } catch (e) {
      console.error(e);
      alert("Error asking Judge Gemini");
    } finally {
      setLoadingStep(null);
    }
  };

  const handleSearch = async () => {
    if (!judgeResult) return;
    setLoadingStep('searching');
    
    // Shortcut: If AI provided a URL, use it directly!
    if (judgeResult.winner_idea.url) {
      const directProduct: Product = {
        title: judgeResult.winner_idea.search_term,
        price: judgeResult.winner_idea.estimated_price,
        url: judgeResult.winner_idea.url,
        rating: "AI Choice"
      };
      setSearchResults([directProduct]);
      setLoadingStep(null);
      return;
    }
    
    try {
      const res = await axios.post(`${API_BASE}/shop/search`, {
        query: judgeResult.winner_idea.search_term
      });
      setSearchResults(res.data);
    } catch (e) {
      console.error(e);
      alert("Error searching Amazon");
    } finally {
      setLoadingStep(null);
    }
  };

  const handleBuy = async (url: string) => {
    setLoadingStep('buying');
    try {
      await axios.post(`${API_BASE}/shop/buy`, { product_url: url });
      setBuyStatus("Browser Opened! Complete your purchase there.");
    } catch (e) {
      console.error(e);
      alert("Error starting purchase");
    } finally {
      setLoadingStep(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 p-8 text-slate-100 font-sans">
      <div className="max-w-5xl mx-auto space-y-8">
        
        {/* Header */}
        <header className="flex items-center justify-between border-b border-slate-800 pb-6">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-red-600 rounded-lg shadow-lg shadow-red-900/50">
              <Gift className="w-8 h-8 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold bg-gradient-to-r from-red-400 to-amber-200 bg-clip-text text-transparent">
                ChristmasShopper AI
              </h1>
              <p className="text-slate-400">Multi-Agent AI Shopping Council</p>
            </div>
          </div>
        </header>

        {/* 1. Select Recipient */}
        <section className="space-y-4">
          <h2 className="text-xl font-semibold flex items-center gap-2">
            <span className="flex items-center justify-center w-8 h-8 rounded-full bg-slate-800 text-sm">1</span>
            Select Recipient
          </h2>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {recipients.map((r, i) => (
              <button
                key={i}
                onClick={() => { setSelectedRecipient(r); setSuggestions(null); setJudgeResult(null); setSearchResults(null); }}
                className={clsx(
                  "p-4 rounded-xl border transition-all text-left group",
                  selectedRecipient?.name === r.name 
                    ? "bg-indigo-950/50 border-indigo-500 ring-2 ring-indigo-500/20" 
                    : "bg-slate-900 border-slate-800 hover:border-slate-600"
                )}
              >
                <div className="font-medium text-lg group-hover:text-indigo-300">{r.name}</div>
                <div className="text-sm text-slate-400">{r.relation} • ${r.budget}</div>
                <div className="text-xs text-slate-500 mt-2 truncate">{r.interests.join(", ")}</div>
              </button>
            ))}
          </div>

          {selectedRecipient && !suggestions && (
             <button
               onClick={handleDeliberate}
               disabled={!!loadingStep}
               className="mt-4 px-6 py-3 bg-indigo-600 hover:bg-indigo-500 rounded-lg font-medium flex items-center gap-2 disabled:opacity-50"
             >
               {loadingStep === 'deliberating' ? <Loader2 className="animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
               Convening the Council
             </button>
          )}
        </section>

        {/* 2. Council Suggestions */}
        {suggestions && (
          <section className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
             <h2 className="text-xl font-semibold flex items-center gap-2">
               <span className="flex items-center justify-center w-8 h-8 rounded-full bg-slate-800 text-sm">2</span>
               Council Suggestions
             </h2>

             <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
               {Object.entries(suggestions).map(([model, idea]) => (
                 <div key={model} className="bg-slate-900 border border-slate-800 rounded-xl p-6 relative overflow-hidden flex flex-col h-full">
                    {idea ? (
                      <>
                        <div className="absolute top-0 right-0 p-4 opacity-10">
                          <Bot className="w-24 h-24" />
                        </div>
                        <div className="relative z-10 flex-1 flex flex-col">
                          <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">{model}</div>
                          
                          {/* Product Image Preview */}
                          {idea.image_url && (
                            <div className="mb-4 bg-white p-2 rounded-lg flex items-center justify-center h-48 overflow-hidden shadow-lg shadow-black/20">
                              <img 
                                src={idea.image_url} 
                                alt={idea.search_term} 
                                className="h-full w-auto object-contain hover:scale-110 transition-transform duration-500" 
                                onError={(e) => {
                                  // If image fails, hide this img element and maybe show a placeholder
                                  e.currentTarget.style.display = 'none';
                                  e.currentTarget.parentElement!.innerHTML = '<div class="text-slate-400 flex flex-col items-center"><svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5A4.8 8 0 0 1 12 8a4.8 8 0 0 1 4.5-5 2.5 2.5 0 0 1 0 5"/></svg><span class="text-xs mt-2">No Image</span></div>'; 
                                }}
                              />
                            </div>
                          )}
                          
                          <h3 className="text-lg font-bold text-indigo-300 mb-1 leading-tight min-h-[3rem]">{idea.search_term}</h3>
                          <div className="flex items-center gap-3 mb-4">
                            <div className="text-sm font-mono text-green-400 font-bold">${idea.estimated_price}</div>
                            {idea.url && (
                              <a href={idea.url} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-400 hover:text-blue-300 underline flex items-center gap-1">
                                 Amazon Link ↗
                              </a>
                            )}
                          </div>

                          <div className="mb-4 bg-slate-800/50 p-4 rounded-lg border border-slate-700/50">
                             <span className="font-bold text-indigo-400 text-[10px] uppercase block mb-1">Elevator Pitch:</span>
                             <p className="text-sm text-slate-200 font-medium leading-relaxed">"{idea.elevator_pitch}"</p>
                          </div>

                          <details className="mt-auto group">
                            <summary className="cursor-pointer text-xs text-slate-500 font-bold uppercase hover:text-slate-300 transition-colors list-none flex items-center gap-2">
                              <span className="group-open:rotate-90 transition-transform">▶</span> Internal Monologue
                            </summary>
                            <div className="mt-2 p-3 bg-slate-950 rounded border border-slate-900 text-xs text-slate-400 italic leading-relaxed">
                              "{idea.thought_process}"
                            </div>
                          </details>
                        </div>
                      </>
                    ) : (
                      <div className="flex flex-col items-center justify-center h-full space-y-4 py-12 animate-pulse">
                         <div className="w-16 h-16 bg-slate-800 rounded-full flex items-center justify-center">
                           <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
                         </div>
                         <div className="text-center">
                           <div className="font-bold text-slate-300">{model}</div>
                           <div className="text-xs text-slate-500 mt-1">is thinking...</div>
                         </div>
                      </div>
                    )}
                 </div>
               ))}
             </div>

             {!judgeResult && (
               <div className="flex justify-center pt-4">
                  <button
                    onClick={handleJudge}
                    disabled={!!loadingStep}
                    className="px-8 py-4 bg-gradient-to-r from-purple-600 to-pink-600 rounded-xl font-bold text-lg shadow-xl shadow-purple-900/20 hover:scale-105 transition-transform flex items-center gap-3 disabled:opacity-50"
                  >
                    {loadingStep === 'judging' ? <Loader2 className="animate-spin" /> : <Gavel className="w-5 h-5" />}
                    Ask Judge Gemini to Decide
                  </button>
               </div>
             )}
          </section>
        )}

        {/* 3. The Verdict */}
        {judgeResult && (
          <section className="space-y-6 animate-in fade-in zoom-in-95 duration-500">
            <h2 className="text-xl font-semibold flex items-center gap-2">
              <span className="flex items-center justify-center w-8 h-8 rounded-full bg-slate-800 text-sm">3</span>
              The Verdict
            </h2>

            <div className="bg-gradient-to-br from-indigo-900 to-slate-900 border border-indigo-500/30 rounded-2xl p-8 relative overflow-hidden shadow-2xl">
               <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20"></div>
               <div className="relative z-10 flex flex-col md:flex-row items-center gap-8 text-center md:text-left">
                  <div className="bg-indigo-500/20 p-6 rounded-full border border-indigo-500/50">
                    <Gift className="w-16 h-16 text-indigo-300" />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2 justify-center md:justify-start text-indigo-400 mb-2 font-medium">
                      <Gavel className="w-4 h-4" />
                      Gemini chose {judgeResult.winner_model}'s idea
                    </div>
                    <h3 className="text-3xl font-bold text-white mb-2">{judgeResult.winner_idea.search_term}</h3>
                    <p className="text-slate-300 max-w-2xl italic">"{judgeResult.judge_reasoning}"</p>
                  </div>
                  <div>
                     {!searchResults && (
                       <button
                         onClick={handleSearch}
                         disabled={!!loadingStep}
                         className="px-6 py-3 bg-white text-indigo-950 font-bold rounded-lg hover:bg-indigo-50 transition-colors flex items-center gap-2"
                       >
                         {loadingStep === 'searching' ? <Loader2 className="animate-spin w-5 h-5" /> : <Search className="w-5 h-5" />}
                         {judgeResult.winner_idea.url ? "Proceed with AI Link" : "Find on Amazon"}
                       </button>
                     )}
                  </div>
               </div>
            </div>
          </section>
        )}

        {/* 4. Search Results */}
        {searchResults && (
          <section className="space-y-6 animate-in fade-in slide-in-from-bottom-8 duration-700">
             <h2 className="text-xl font-semibold flex items-center gap-2">
               <span className="flex items-center justify-center w-8 h-8 rounded-full bg-slate-800 text-sm">4</span>
               Available Products
             </h2>

             {searchResults.length === 0 ? (
               <div className="p-8 text-center border border-dashed border-slate-700 rounded-xl text-slate-500">
                 No results found.
               </div>
             ) : (
               <div className="grid grid-cols-1 gap-4">
                 {searchResults.map((product, i) => (
                   <div key={i} className="flex items-center gap-4 bg-slate-900 p-4 rounded-xl border border-slate-800 hover:border-slate-600 transition-colors group">
                      <div className="flex-1 min-w-0">
                        <h4 className="font-medium truncate pr-4 text-slate-200 group-hover:text-indigo-400 transition-colors">{product.title}</h4>
                        <div className="flex items-center gap-4 mt-1 text-sm">
                          <span className="text-green-400 font-bold">${product.price}</span>
                          <span className="text-yellow-500 flex items-center gap-1">★ {product.rating}</span>
                        </div>
                      </div>
                      <button
                        onClick={() => handleBuy(product.url)}
                        disabled={!!loadingStep}
                        className="px-4 py-2 bg-slate-800 hover:bg-green-600 hover:text-white rounded-lg font-medium transition-all flex items-center gap-2 whitespace-nowrap"
                      >
                         <ShoppingCart className="w-4 h-4" />
                         Buy Now
                      </button>
                   </div>
                 ))}
               </div>
             )}
          </section>
        )}
        
        {/* Buy Status Notification */}
        {buyStatus && (
          <div className="fixed bottom-8 right-8 bg-green-900 border border-green-700 text-green-100 p-4 rounded-xl shadow-2xl animate-in slide-in-from-right flex items-center gap-3">
             <div className="p-2 bg-green-800 rounded-full">
               <Check className="w-5 h-5" />
             </div>
             <div>
               <div className="font-bold">Action Required</div>
               <div className="text-sm text-green-200">{buyStatus}</div>
             </div>
          </div>
        )}

      </div>
    </div>
  )
}

export default App

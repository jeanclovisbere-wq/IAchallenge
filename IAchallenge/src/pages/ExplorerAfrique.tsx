import React from "react";
import { Search, Mic } from "lucide-react";

interface ExplorerAfriqueProps {
  searchQuery: string;
  setSearchQuery: (v: string) => void;
  handleSuggestionClick: (text: string) => void;
}

export default function ExplorerAfrique({ searchQuery, setSearchQuery, handleSuggestionClick }: ExplorerAfriqueProps) {
  const countries = [
    { title: "Burkina Faso (Royaume de Yatenga)", desc: "Moyeu du peuple Mossi. Berceau de la technique de restauration agroécologique du Zaï et d'un patrimoine médicinal des plantes sèches unique.", capital: "Ouagadougou", language: "Mooré", emoji: "🇧🇫" },
    { title: "Empire du Mali ancestral", desc: "Établi au XIIIe siècle par Soundiata Keïta. A abrité la proclamation de la Charte de Kurukan Fuga prônant le respect mutuel et l'humanisme.", capital: "Ségou / Bamako", language: "Bambara / Mandingue", emoji: "🇲🇱" },
    { title: "Sénégal (Louga & Fouta)", desc: "Région marquée par l'hospitalité de la 'Teranga Wolof', la poésie islamique chantée et des pratiques agricoles adaptées au sable fin.", capital: "Louga", language: "Wolof", emoji: "🇸🇳" },
    { title: "Sud-ouest Nigéria (Pays Yoruba)", desc: "Terre du système oraculaire de l'Ifá regroupant 256 volumes de poésie thérapeutique et philosophique d'harmonie.", capital: "Osun / Oyo", language: "Yoruba", emoji: "🇳🇬" },
    { title: "République Démocratique du Congo", desc: "Bassin forestier abritant les peuples de transmission orale et de chants polyphoniques pour le maintien biologique du climat.", capital: "Goma / Kinshasa", language: "Swahili / Lingala", emoji: "🇨🇩" },
  ];

  return (
    <div className="px-6 md:px-12 py-8 max-w-5xl mx-auto w-full space-y-8">
      <div className="border-b border-[#E5E7EB] pb-4">
        <h2 className="text-xl font-bold font-display text-[#344035]">🌍 Explorer l'Afrique des Savoirs</h2>
        <p className="text-xs text-[#354e38]/60 mt-0.5">Parcourez les pays, empires d'histoire et peuples d'Afrique préservés.</p>
      </div>
      <div className="bg-white p-4 rounded-3xl border border-[#E5E7EB] flex items-center gap-2">
        <Search size={16} className="text-[#5FAF68]" />
        <input type="text" placeholder="Filtrer par pays, culture ou ethnie (Mali, Mossi, Wolof...)" value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="w-full bg-transparent outline-none text-xs font-semibold" />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {countries.filter((c) => !searchQuery || c.title.toLowerCase().includes(searchQuery.toLowerCase()) || c.desc.toLowerCase().includes(searchQuery.toLowerCase())).map((country, i) => (
          <div key={i} className="bg-white p-5 rounded-2xl border border-[#E5E7EB] hover:border-[#5FAF68] hover:shadow-md transition-all flex flex-col justify-between">
            <div>
              <div className="flex justify-between items-start mb-4">
                <span className="text-3xl">{country.emoji}</span>
                <span className="px-2.5 py-1 bg-[#DFF2E1] text-[#354e38] font-bold text-[10px] rounded-full">{country.language}</span>
              </div>
              <h3 className="font-bold text-sm text-[#344035]">{country.title}</h3>
              <p className="text-xs text-[#354e38]/70 mt-2 leading-relaxed">{country.desc}</p>
            </div>
            <div className="pt-4 mt-4 border-t border-[#E5E7EB] flex justify-between items-center text-[10px]">
              <span className="text-slate-400">Centre historique : {country.capital}</span>
              <button onClick={() => handleSuggestionClick("Parle-moi des traditions de " + country.title)} className="text-[#5FAF68] font-extrabold flex items-center gap-1 hover:underline">
                En parler <Mic size={11} />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

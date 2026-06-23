import React from "react";

export default function MonCompte() {
  return (
    <div className="px-6 md:px-12 py-8 max-w-3xl mx-auto w-full space-y-6">
      <div className="border-b border-[#E5E7EB] pb-4">
        <h2 className="text-xl font-bold font-display text-[#334034]">👤 Mon Compte de Contributeur</h2>
        <p className="text-xs text-[#354e38]/60 mt-0.5">Votre engagement en faveur de la transmission cognitive.</p>
      </div>
      <div className="bg-white p-6 rounded-3xl border border-[#E5E7EB] shadow-sm flex flex-col md:flex-row items-center gap-6">
        <img
          src="https://images.unsplash.com/photo-1531123897727-8f129e1688ce?auto=format&fit=crop&q=80&w=260"
          alt="Aminata D."
          className="w-24 h-24 rounded-full object-cover border-4 border-[#DFF2E1]"
        />
        <div className="space-y-2 flex-1 text-center md:text-left">
          <h3 className="text-lg font-bold text-[#344035]">Aminata D.</h3>
          <p className="text-xs text-[#5FAF68] font-bold">Rôle : Gardienne de la parole de Ségou</p>
          <p className="text-xs text-[#354e38]/70">Ayant déposé 4 récits traditionnels authentifiés avec succès dans la bibliothèque.</p>
          <div className="pt-2 flex justify-center md:justify-start gap-4">
            <div className="bg-[#F4F1E8] px-3 py-1.5 rounded-xl text-center">
              <span className="block text-xs font-bold text-[#344035]">250</span>
              <span className="text-[9px] text-[#354e38]/60">Points sagesse</span>
            </div>
            <div className="bg-[#DFF2E1]/60 px-3 py-1.5 rounded-xl text-center">
              <span className="block text-xs font-bold text-[#5FAF68]">Niveau 3</span>
              <span className="text-[9px] text-[#354e38]/60">Rang sainte</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

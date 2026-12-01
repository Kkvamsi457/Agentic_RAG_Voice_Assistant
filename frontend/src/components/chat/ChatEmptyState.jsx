import React, { useState } from "react";
import { Bot, Check, Copy, FileText, Search, Calculator, Code2, Sparkles, ChevronRight } from "lucide-react";
import { toolMeta, examples } from "../../utils/constants.js";

function LandingPage({ onExample }) {
  return (
    <div className="landing">
      <div className="landing-glow glow-one" />

      <div className="landing-glow glow-two" />

      <div className="hero-logo">
        <Sparkles size={27} />
      </div>

      <div className="eyebrow">AGENTIC RAG · MULTI-TOOL ASSISTANT</div>

      <h1>
        Intelligent answers,
        <br />
        <span>grounded in your documents.</span>
      </h1>

      <p className="hero-copy">
        Atlas routes every request to the right tool — RAG Search, Python
        Interpreter, Calculator, or Direct Answer — then presents the result
        with clear sources.
      </p>

      <div className="tool-strip">
        <ToolMini icon={<Search size={15} />} label="RAG Search" color="blue" />

        <ToolMini
          icon={<Code2 size={15} />}
          label="Python Interpreter"
          color="green"
        />

        <ToolMini
          icon={<Calculator size={15} />}
          label="Calculator"
          color="purple"
        />

        <ToolMini icon={<Bot size={15} />} label="Direct Answer" color="gray" />
      </div>

      <div className="example-heading">Try an example</div>

      <div className="example-grid">
        {examples.map((example, index) => (
          <button
            className="example-card"
            key={index}
            onClick={() => onExample(example)}
          >
            <span>{example}</span>

            <ChevronRight size={16} />
          </button>
        ))}
      </div>
    </div>
  );
}

function ToolMini({ icon, label, color }) {
  return (
    <div className={`tool-mini ${color}`}>
      {icon}

      <span>{label}</span>
    </div>
  );
}

function WorkingIndicator({ label }) {
  return (
    <div className="working-row">
      <div className="assistant-avatar working-avatar">
        <Bot size={16} />
      </div>

      <div className="working-card">
        <div className="working-dots">
          <i />

          <i />

          <i />
        </div>

        <span>{label}</span>
      </div>
    </div>
  );
}


export { LandingPage, ToolMini, WorkingIndicator };


function $parcel$interopDefault(a) {
  return a && a.__esModule ? a.default : a;
}
/**
 * Philips Shaver Card for Home Assistant
 * https://github.com/mtheli/philips_shaver_card
 */ /**
 * @license
 * Copyright 2019 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */ const $06bdd16cbb4a41b3$var$t = globalThis, $06bdd16cbb4a41b3$export$b4d10f6001c083c2 = $06bdd16cbb4a41b3$var$t.ShadowRoot && (void 0 === $06bdd16cbb4a41b3$var$t.ShadyCSS || $06bdd16cbb4a41b3$var$t.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, $06bdd16cbb4a41b3$var$s = Symbol(), $06bdd16cbb4a41b3$var$o = new WeakMap;
class $06bdd16cbb4a41b3$export$505d1e8739bad805 {
    constructor(t, e, o){
        if (this._$cssResult$ = !0, o !== $06bdd16cbb4a41b3$var$s) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
        this.cssText = t, this.t = e;
    }
    get styleSheet() {
        let t = this.o;
        const s = this.t;
        if ($06bdd16cbb4a41b3$export$b4d10f6001c083c2 && void 0 === t) {
            const e = void 0 !== s && 1 === s.length;
            e && (t = $06bdd16cbb4a41b3$var$o.get(s)), void 0 === t && ((this.o = t = new CSSStyleSheet).replaceSync(this.cssText), e && $06bdd16cbb4a41b3$var$o.set(s, t));
        }
        return t;
    }
    toString() {
        return this.cssText;
    }
}
const $06bdd16cbb4a41b3$export$8d80f9cac07cdb3 = (t)=>new $06bdd16cbb4a41b3$export$505d1e8739bad805("string" == typeof t ? t : t + "", void 0, $06bdd16cbb4a41b3$var$s), $06bdd16cbb4a41b3$export$dbf350e5966cf602 = (t, ...e)=>{
    const o = 1 === t.length ? t[0] : e.reduce((e, s, o)=>e + ((t)=>{
            if (!0 === t._$cssResult$) return t.cssText;
            if ("number" == typeof t) return t;
            throw Error("Value passed to 'css' function must be a 'css' function result: " + t + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
        })(s) + t[o + 1], t[0]);
    return new $06bdd16cbb4a41b3$export$505d1e8739bad805(o, t, $06bdd16cbb4a41b3$var$s);
}, $06bdd16cbb4a41b3$export$2ca4a66ec4cecb90 = (s, o)=>{
    if ($06bdd16cbb4a41b3$export$b4d10f6001c083c2) s.adoptedStyleSheets = o.map((t)=>t instanceof CSSStyleSheet ? t : t.styleSheet);
    else for (const e of o){
        const o = document.createElement("style"), n = $06bdd16cbb4a41b3$var$t.litNonce;
        void 0 !== n && o.setAttribute("nonce", n), o.textContent = e.cssText, s.appendChild(o);
    }
}, $06bdd16cbb4a41b3$export$ee69dfd951e24778 = $06bdd16cbb4a41b3$export$b4d10f6001c083c2 ? (t)=>t : (t)=>t instanceof CSSStyleSheet ? ((t)=>{
        let e = "";
        for (const s of t.cssRules)e += s.cssText;
        return $06bdd16cbb4a41b3$export$8d80f9cac07cdb3(e);
    })(t) : t;


/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */ const { is: $375b48187e686ca2$var$i, defineProperty: $375b48187e686ca2$var$e, getOwnPropertyDescriptor: $375b48187e686ca2$var$h, getOwnPropertyNames: $375b48187e686ca2$var$r, getOwnPropertySymbols: $375b48187e686ca2$var$o, getPrototypeOf: $375b48187e686ca2$var$n } = Object, $375b48187e686ca2$var$a = globalThis, $375b48187e686ca2$var$c = $375b48187e686ca2$var$a.trustedTypes, $375b48187e686ca2$var$l = $375b48187e686ca2$var$c ? $375b48187e686ca2$var$c.emptyScript : "", $375b48187e686ca2$var$p = $375b48187e686ca2$var$a.reactiveElementPolyfillSupport, $375b48187e686ca2$var$d = (t, s)=>t, $375b48187e686ca2$export$7312b35fbf521afb = {
    toAttribute (t, s) {
        switch(s){
            case Boolean:
                t = t ? $375b48187e686ca2$var$l : null;
                break;
            case Object:
            case Array:
                t = null == t ? t : JSON.stringify(t);
        }
        return t;
    },
    fromAttribute (t, s) {
        let i = t;
        switch(s){
            case Boolean:
                i = null !== t;
                break;
            case Number:
                i = null === t ? null : Number(t);
                break;
            case Object:
            case Array:
                try {
                    i = JSON.parse(t);
                } catch (t) {
                    i = null;
                }
        }
        return i;
    }
}, $375b48187e686ca2$export$53a6892c50694894 = (t, s)=>!$375b48187e686ca2$var$i(t, s), $375b48187e686ca2$var$b = {
    attribute: !0,
    type: String,
    converter: $375b48187e686ca2$export$7312b35fbf521afb,
    reflect: !1,
    useDefault: !1,
    hasChanged: $375b48187e686ca2$export$53a6892c50694894
};
Symbol.metadata ??= Symbol("metadata"), $375b48187e686ca2$var$a.litPropertyMetadata ??= new WeakMap;
class $375b48187e686ca2$export$c7c07a37856565d extends HTMLElement {
    static addInitializer(t) {
        this._$Ei(), (this.l ??= []).push(t);
    }
    static get observedAttributes() {
        return this.finalize(), this._$Eh && [
            ...this._$Eh.keys()
        ];
    }
    static createProperty(t, s = $375b48187e686ca2$var$b) {
        if (s.state && (s.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(t) && ((s = Object.create(s)).wrapped = !0), this.elementProperties.set(t, s), !s.noAccessor) {
            const i = Symbol(), h = this.getPropertyDescriptor(t, i, s);
            void 0 !== h && $375b48187e686ca2$var$e(this.prototype, t, h);
        }
    }
    static getPropertyDescriptor(t, s, i) {
        const { get: e, set: r } = $375b48187e686ca2$var$h(this.prototype, t) ?? {
            get () {
                return this[s];
            },
            set (t) {
                this[s] = t;
            }
        };
        return {
            get: e,
            set (s) {
                const h = e?.call(this);
                r?.call(this, s), this.requestUpdate(t, h, i);
            },
            configurable: !0,
            enumerable: !0
        };
    }
    static getPropertyOptions(t) {
        return this.elementProperties.get(t) ?? $375b48187e686ca2$var$b;
    }
    static _$Ei() {
        if (this.hasOwnProperty($375b48187e686ca2$var$d("elementProperties"))) return;
        const t = $375b48187e686ca2$var$n(this);
        t.finalize(), void 0 !== t.l && (this.l = [
            ...t.l
        ]), this.elementProperties = new Map(t.elementProperties);
    }
    static finalize() {
        if (this.hasOwnProperty($375b48187e686ca2$var$d("finalized"))) return;
        if (this.finalized = !0, this._$Ei(), this.hasOwnProperty($375b48187e686ca2$var$d("properties"))) {
            const t = this.properties, s = [
                ...$375b48187e686ca2$var$r(t),
                ...$375b48187e686ca2$var$o(t)
            ];
            for (const i of s)this.createProperty(i, t[i]);
        }
        const t = this[Symbol.metadata];
        if (null !== t) {
            const s = litPropertyMetadata.get(t);
            if (void 0 !== s) for (const [t, i] of s)this.elementProperties.set(t, i);
        }
        this._$Eh = new Map;
        for (const [t, s] of this.elementProperties){
            const i = this._$Eu(t, s);
            void 0 !== i && this._$Eh.set(i, t);
        }
        this.elementStyles = this.finalizeStyles(this.styles);
    }
    static finalizeStyles(s) {
        const i = [];
        if (Array.isArray(s)) {
            const e = new Set(s.flat(1 / 0).reverse());
            for (const s of e)i.unshift((0, $06bdd16cbb4a41b3$export$ee69dfd951e24778)(s));
        } else void 0 !== s && i.push((0, $06bdd16cbb4a41b3$export$ee69dfd951e24778)(s));
        return i;
    }
    static _$Eu(t, s) {
        const i = s.attribute;
        return !1 === i ? void 0 : "string" == typeof i ? i : "string" == typeof t ? t.toLowerCase() : void 0;
    }
    constructor(){
        super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
    }
    _$Ev() {
        this._$ES = new Promise((t)=>this.enableUpdating = t), this._$AL = new Map, this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((t)=>t(this));
    }
    addController(t) {
        (this._$EO ??= new Set).add(t), void 0 !== this.renderRoot && this.isConnected && t.hostConnected?.();
    }
    removeController(t) {
        this._$EO?.delete(t);
    }
    _$E_() {
        const t = new Map, s = this.constructor.elementProperties;
        for (const i of s.keys())this.hasOwnProperty(i) && (t.set(i, this[i]), delete this[i]);
        t.size > 0 && (this._$Ep = t);
    }
    createRenderRoot() {
        const t = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
        return (0, $06bdd16cbb4a41b3$export$2ca4a66ec4cecb90)(t, this.constructor.elementStyles), t;
    }
    connectedCallback() {
        this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((t)=>t.hostConnected?.());
    }
    enableUpdating(t) {}
    disconnectedCallback() {
        this._$EO?.forEach((t)=>t.hostDisconnected?.());
    }
    attributeChangedCallback(t, s, i) {
        this._$AK(t, i);
    }
    _$ET(t, s) {
        const i = this.constructor.elementProperties.get(t), e = this.constructor._$Eu(t, i);
        if (void 0 !== e && !0 === i.reflect) {
            const h = (void 0 !== i.converter?.toAttribute ? i.converter : $375b48187e686ca2$export$7312b35fbf521afb).toAttribute(s, i.type);
            this._$Em = t, null == h ? this.removeAttribute(e) : this.setAttribute(e, h), this._$Em = null;
        }
    }
    _$AK(t, s) {
        const i = this.constructor, e = i._$Eh.get(t);
        if (void 0 !== e && this._$Em !== e) {
            const t = i.getPropertyOptions(e), h = "function" == typeof t.converter ? {
                fromAttribute: t.converter
            } : void 0 !== t.converter?.fromAttribute ? t.converter : $375b48187e686ca2$export$7312b35fbf521afb;
            this._$Em = e;
            const r = h.fromAttribute(s, t.type);
            this[e] = r ?? this._$Ej?.get(e) ?? r, this._$Em = null;
        }
    }
    requestUpdate(t, s, i, e = !1, h) {
        if (void 0 !== t) {
            const r = this.constructor;
            if (!1 === e && (h = this[t]), i ??= r.getPropertyOptions(t), !((i.hasChanged ?? $375b48187e686ca2$export$53a6892c50694894)(h, s) || i.useDefault && i.reflect && h === this._$Ej?.get(t) && !this.hasAttribute(r._$Eu(t, i)))) return;
            this.C(t, s, i);
        }
        !1 === this.isUpdatePending && (this._$ES = this._$EP());
    }
    C(t, s, { useDefault: i, reflect: e, wrapped: h }, r) {
        i && !(this._$Ej ??= new Map).has(t) && (this._$Ej.set(t, r ?? s ?? this[t]), !0 !== h || void 0 !== r) || (this._$AL.has(t) || (this.hasUpdated || i || (s = void 0), this._$AL.set(t, s)), !0 === e && this._$Em !== t && (this._$Eq ??= new Set).add(t));
    }
    async _$EP() {
        this.isUpdatePending = !0;
        try {
            await this._$ES;
        } catch (t) {
            Promise.reject(t);
        }
        const t = this.scheduleUpdate();
        return null != t && await t, !this.isUpdatePending;
    }
    scheduleUpdate() {
        return this.performUpdate();
    }
    performUpdate() {
        if (!this.isUpdatePending) return;
        if (!this.hasUpdated) {
            if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
                for (const [t, s] of this._$Ep)this[t] = s;
                this._$Ep = void 0;
            }
            const t = this.constructor.elementProperties;
            if (t.size > 0) for (const [s, i] of t){
                const { wrapped: t } = i, e = this[s];
                !0 !== t || this._$AL.has(s) || void 0 === e || this.C(s, void 0, i, e);
            }
        }
        let t = !1;
        const s = this._$AL;
        try {
            t = this.shouldUpdate(s), t ? (this.willUpdate(s), this._$EO?.forEach((t)=>t.hostUpdate?.()), this.update(s)) : this._$EM();
        } catch (s) {
            throw t = !1, this._$EM(), s;
        }
        t && this._$AE(s);
    }
    willUpdate(t) {}
    _$AE(t) {
        this._$EO?.forEach((t)=>t.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(t)), this.updated(t);
    }
    _$EM() {
        this._$AL = new Map, this.isUpdatePending = !1;
    }
    get updateComplete() {
        return this.getUpdateComplete();
    }
    getUpdateComplete() {
        return this._$ES;
    }
    shouldUpdate(t) {
        return !0;
    }
    update(t) {
        this._$Eq &&= this._$Eq.forEach((t)=>this._$ET(t, this[t])), this._$EM();
    }
    updated(t) {}
    firstUpdated(t) {}
}
$375b48187e686ca2$export$c7c07a37856565d.elementStyles = [], $375b48187e686ca2$export$c7c07a37856565d.shadowRootOptions = {
    mode: "open"
}, $375b48187e686ca2$export$c7c07a37856565d[$375b48187e686ca2$var$d("elementProperties")] = new Map, $375b48187e686ca2$export$c7c07a37856565d[$375b48187e686ca2$var$d("finalized")] = new Map, $375b48187e686ca2$var$p?.({
    ReactiveElement: $375b48187e686ca2$export$c7c07a37856565d
}), ($375b48187e686ca2$var$a.reactiveElementVersions ??= []).push("2.1.2");


/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */ const $d33ef1320595a3ac$var$t = globalThis, $d33ef1320595a3ac$var$i = (t)=>t, $d33ef1320595a3ac$var$s = $d33ef1320595a3ac$var$t.trustedTypes, $d33ef1320595a3ac$var$e = $d33ef1320595a3ac$var$s ? $d33ef1320595a3ac$var$s.createPolicy("lit-html", {
    createHTML: (t)=>t
}) : void 0, $d33ef1320595a3ac$var$h = "$lit$", $d33ef1320595a3ac$var$o = `lit$${Math.random().toFixed(9).slice(2)}$`, $d33ef1320595a3ac$var$n = "?" + $d33ef1320595a3ac$var$o, $d33ef1320595a3ac$var$r = `<${$d33ef1320595a3ac$var$n}>`, $d33ef1320595a3ac$var$l = document, $d33ef1320595a3ac$var$c = ()=>$d33ef1320595a3ac$var$l.createComment(""), $d33ef1320595a3ac$var$a = (t)=>null === t || "object" != typeof t && "function" != typeof t, $d33ef1320595a3ac$var$u = Array.isArray, $d33ef1320595a3ac$var$d = (t)=>$d33ef1320595a3ac$var$u(t) || "function" == typeof t?.[Symbol.iterator], $d33ef1320595a3ac$var$f = "[ \t\n\f\r]", $d33ef1320595a3ac$var$v = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, $d33ef1320595a3ac$var$_ = /-->/g, $d33ef1320595a3ac$var$m = />/g, $d33ef1320595a3ac$var$p = RegExp(`>|${$d33ef1320595a3ac$var$f}(?:([^\\s"'>=/]+)(${$d33ef1320595a3ac$var$f}*=${$d33ef1320595a3ac$var$f}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), $d33ef1320595a3ac$var$g = /'/g, $d33ef1320595a3ac$var$$ = /"/g, $d33ef1320595a3ac$var$y = /^(?:script|style|textarea|title)$/i, $d33ef1320595a3ac$var$x = (t)=>(i, ...s)=>({
            _$litType$: t,
            strings: i,
            values: s
        }), $d33ef1320595a3ac$export$c0bb0b647f701bb5 = $d33ef1320595a3ac$var$x(1), $d33ef1320595a3ac$export$7ed1367e7fa1ad68 = $d33ef1320595a3ac$var$x(2), $d33ef1320595a3ac$export$47d5b44d225be5b4 = $d33ef1320595a3ac$var$x(3), $d33ef1320595a3ac$export$9c068ae9cc5db4e8 = Symbol.for("lit-noChange"), $d33ef1320595a3ac$export$45b790e32b2810ee = Symbol.for("lit-nothing"), $d33ef1320595a3ac$var$C = new WeakMap, $d33ef1320595a3ac$var$P = $d33ef1320595a3ac$var$l.createTreeWalker($d33ef1320595a3ac$var$l, 129);
function $d33ef1320595a3ac$var$V(t, i) {
    if (!$d33ef1320595a3ac$var$u(t) || !t.hasOwnProperty("raw")) throw Error("invalid template strings array");
    return void 0 !== $d33ef1320595a3ac$var$e ? $d33ef1320595a3ac$var$e.createHTML(i) : i;
}
const $d33ef1320595a3ac$var$N = (t, i)=>{
    const s = t.length - 1, e = [];
    let n, l = 2 === i ? "<svg>" : 3 === i ? "<math>" : "", c = $d33ef1320595a3ac$var$v;
    for(let i = 0; i < s; i++){
        const s = t[i];
        let a, u, d = -1, f = 0;
        for(; f < s.length && (c.lastIndex = f, u = c.exec(s), null !== u);)f = c.lastIndex, c === $d33ef1320595a3ac$var$v ? "!--" === u[1] ? c = $d33ef1320595a3ac$var$_ : void 0 !== u[1] ? c = $d33ef1320595a3ac$var$m : void 0 !== u[2] ? ($d33ef1320595a3ac$var$y.test(u[2]) && (n = RegExp("</" + u[2], "g")), c = $d33ef1320595a3ac$var$p) : void 0 !== u[3] && (c = $d33ef1320595a3ac$var$p) : c === $d33ef1320595a3ac$var$p ? ">" === u[0] ? (c = n ?? $d33ef1320595a3ac$var$v, d = -1) : void 0 === u[1] ? d = -2 : (d = c.lastIndex - u[2].length, a = u[1], c = void 0 === u[3] ? $d33ef1320595a3ac$var$p : '"' === u[3] ? $d33ef1320595a3ac$var$$ : $d33ef1320595a3ac$var$g) : c === $d33ef1320595a3ac$var$$ || c === $d33ef1320595a3ac$var$g ? c = $d33ef1320595a3ac$var$p : c === $d33ef1320595a3ac$var$_ || c === $d33ef1320595a3ac$var$m ? c = $d33ef1320595a3ac$var$v : (c = $d33ef1320595a3ac$var$p, n = void 0);
        const x = c === $d33ef1320595a3ac$var$p && t[i + 1].startsWith("/>") ? " " : "";
        l += c === $d33ef1320595a3ac$var$v ? s + $d33ef1320595a3ac$var$r : d >= 0 ? (e.push(a), s.slice(0, d) + $d33ef1320595a3ac$var$h + s.slice(d) + $d33ef1320595a3ac$var$o + x) : s + $d33ef1320595a3ac$var$o + (-2 === d ? i : x);
    }
    return [
        $d33ef1320595a3ac$var$V(t, l + (t[s] || "<?>") + (2 === i ? "</svg>" : 3 === i ? "</math>" : "")),
        e
    ];
};
class $d33ef1320595a3ac$var$S {
    constructor({ strings: t, _$litType$: i }, e){
        let r;
        this.parts = [];
        let l = 0, a = 0;
        const u = t.length - 1, d = this.parts, [f, v] = $d33ef1320595a3ac$var$N(t, i);
        if (this.el = $d33ef1320595a3ac$var$S.createElement(f, e), $d33ef1320595a3ac$var$P.currentNode = this.el.content, 2 === i || 3 === i) {
            const t = this.el.content.firstChild;
            t.replaceWith(...t.childNodes);
        }
        for(; null !== (r = $d33ef1320595a3ac$var$P.nextNode()) && d.length < u;){
            if (1 === r.nodeType) {
                if (r.hasAttributes()) for (const t of r.getAttributeNames())if (t.endsWith($d33ef1320595a3ac$var$h)) {
                    const i = v[a++], s = r.getAttribute(t).split($d33ef1320595a3ac$var$o), e = /([.?@])?(.*)/.exec(i);
                    d.push({
                        type: 1,
                        index: l,
                        name: e[2],
                        strings: s,
                        ctor: "." === e[1] ? $d33ef1320595a3ac$var$I : "?" === e[1] ? $d33ef1320595a3ac$var$L : "@" === e[1] ? $d33ef1320595a3ac$var$z : $d33ef1320595a3ac$var$H
                    }), r.removeAttribute(t);
                } else t.startsWith($d33ef1320595a3ac$var$o) && (d.push({
                    type: 6,
                    index: l
                }), r.removeAttribute(t));
                if ($d33ef1320595a3ac$var$y.test(r.tagName)) {
                    const t = r.textContent.split($d33ef1320595a3ac$var$o), i = t.length - 1;
                    if (i > 0) {
                        r.textContent = $d33ef1320595a3ac$var$s ? $d33ef1320595a3ac$var$s.emptyScript : "";
                        for(let s = 0; s < i; s++)r.append(t[s], $d33ef1320595a3ac$var$c()), $d33ef1320595a3ac$var$P.nextNode(), d.push({
                            type: 2,
                            index: ++l
                        });
                        r.append(t[i], $d33ef1320595a3ac$var$c());
                    }
                }
            } else if (8 === r.nodeType) {
                if (r.data === $d33ef1320595a3ac$var$n) d.push({
                    type: 2,
                    index: l
                });
                else {
                    let t = -1;
                    for(; -1 !== (t = r.data.indexOf($d33ef1320595a3ac$var$o, t + 1));)d.push({
                        type: 7,
                        index: l
                    }), t += $d33ef1320595a3ac$var$o.length - 1;
                }
            }
            l++;
        }
    }
    static createElement(t, i) {
        const s = $d33ef1320595a3ac$var$l.createElement("template");
        return s.innerHTML = t, s;
    }
}
function $d33ef1320595a3ac$var$M(t, i, s = t, e) {
    if (i === $d33ef1320595a3ac$export$9c068ae9cc5db4e8) return i;
    let h = void 0 !== e ? s._$Co?.[e] : s._$Cl;
    const o = $d33ef1320595a3ac$var$a(i) ? void 0 : i._$litDirective$;
    return h?.constructor !== o && (h?._$AO?.(!1), void 0 === o ? h = void 0 : (h = new o(t), h._$AT(t, s, e)), void 0 !== e ? (s._$Co ??= [])[e] = h : s._$Cl = h), void 0 !== h && (i = $d33ef1320595a3ac$var$M(t, h._$AS(t, i.values), h, e)), i;
}
class $d33ef1320595a3ac$var$R {
    constructor(t, i){
        this._$AV = [], this._$AN = void 0, this._$AD = t, this._$AM = i;
    }
    get parentNode() {
        return this._$AM.parentNode;
    }
    get _$AU() {
        return this._$AM._$AU;
    }
    u(t) {
        const { el: { content: i }, parts: s } = this._$AD, e = (t?.creationScope ?? $d33ef1320595a3ac$var$l).importNode(i, !0);
        $d33ef1320595a3ac$var$P.currentNode = e;
        let h = $d33ef1320595a3ac$var$P.nextNode(), o = 0, n = 0, r = s[0];
        for(; void 0 !== r;){
            if (o === r.index) {
                let i;
                2 === r.type ? i = new $d33ef1320595a3ac$var$k(h, h.nextSibling, this, t) : 1 === r.type ? i = new r.ctor(h, r.name, r.strings, this, t) : 6 === r.type && (i = new $d33ef1320595a3ac$var$Z(h, this, t)), this._$AV.push(i), r = s[++n];
            }
            o !== r?.index && (h = $d33ef1320595a3ac$var$P.nextNode(), o++);
        }
        return $d33ef1320595a3ac$var$P.currentNode = $d33ef1320595a3ac$var$l, e;
    }
    p(t) {
        let i = 0;
        for (const s of this._$AV)void 0 !== s && (void 0 !== s.strings ? (s._$AI(t, s, i), i += s.strings.length - 2) : s._$AI(t[i])), i++;
    }
}
class $d33ef1320595a3ac$var$k {
    get _$AU() {
        return this._$AM?._$AU ?? this._$Cv;
    }
    constructor(t, i, s, e){
        this.type = 2, this._$AH = $d33ef1320595a3ac$export$45b790e32b2810ee, this._$AN = void 0, this._$AA = t, this._$AB = i, this._$AM = s, this.options = e, this._$Cv = e?.isConnected ?? !0;
    }
    get parentNode() {
        let t = this._$AA.parentNode;
        const i = this._$AM;
        return void 0 !== i && 11 === t?.nodeType && (t = i.parentNode), t;
    }
    get startNode() {
        return this._$AA;
    }
    get endNode() {
        return this._$AB;
    }
    _$AI(t, i = this) {
        t = $d33ef1320595a3ac$var$M(this, t, i), $d33ef1320595a3ac$var$a(t) ? t === $d33ef1320595a3ac$export$45b790e32b2810ee || null == t || "" === t ? (this._$AH !== $d33ef1320595a3ac$export$45b790e32b2810ee && this._$AR(), this._$AH = $d33ef1320595a3ac$export$45b790e32b2810ee) : t !== this._$AH && t !== $d33ef1320595a3ac$export$9c068ae9cc5db4e8 && this._(t) : void 0 !== t._$litType$ ? this.$(t) : void 0 !== t.nodeType ? this.T(t) : $d33ef1320595a3ac$var$d(t) ? this.k(t) : this._(t);
    }
    O(t) {
        return this._$AA.parentNode.insertBefore(t, this._$AB);
    }
    T(t) {
        this._$AH !== t && (this._$AR(), this._$AH = this.O(t));
    }
    _(t) {
        this._$AH !== $d33ef1320595a3ac$export$45b790e32b2810ee && $d33ef1320595a3ac$var$a(this._$AH) ? this._$AA.nextSibling.data = t : this.T($d33ef1320595a3ac$var$l.createTextNode(t)), this._$AH = t;
    }
    $(t) {
        const { values: i, _$litType$: s } = t, e = "number" == typeof s ? this._$AC(t) : (void 0 === s.el && (s.el = $d33ef1320595a3ac$var$S.createElement($d33ef1320595a3ac$var$V(s.h, s.h[0]), this.options)), s);
        if (this._$AH?._$AD === e) this._$AH.p(i);
        else {
            const t = new $d33ef1320595a3ac$var$R(e, this), s = t.u(this.options);
            t.p(i), this.T(s), this._$AH = t;
        }
    }
    _$AC(t) {
        let i = $d33ef1320595a3ac$var$C.get(t.strings);
        return void 0 === i && $d33ef1320595a3ac$var$C.set(t.strings, i = new $d33ef1320595a3ac$var$S(t)), i;
    }
    k(t) {
        $d33ef1320595a3ac$var$u(this._$AH) || (this._$AH = [], this._$AR());
        const i = this._$AH;
        let s, e = 0;
        for (const h of t)e === i.length ? i.push(s = new $d33ef1320595a3ac$var$k(this.O($d33ef1320595a3ac$var$c()), this.O($d33ef1320595a3ac$var$c()), this, this.options)) : s = i[e], s._$AI(h), e++;
        e < i.length && (this._$AR(s && s._$AB.nextSibling, e), i.length = e);
    }
    _$AR(t = this._$AA.nextSibling, s) {
        for(this._$AP?.(!1, !0, s); t !== this._$AB;){
            const s = $d33ef1320595a3ac$var$i(t).nextSibling;
            $d33ef1320595a3ac$var$i(t).remove(), t = s;
        }
    }
    setConnected(t) {
        void 0 === this._$AM && (this._$Cv = t, this._$AP?.(t));
    }
}
class $d33ef1320595a3ac$var$H {
    get tagName() {
        return this.element.tagName;
    }
    get _$AU() {
        return this._$AM._$AU;
    }
    constructor(t, i, s, e, h){
        this.type = 1, this._$AH = $d33ef1320595a3ac$export$45b790e32b2810ee, this._$AN = void 0, this.element = t, this.name = i, this._$AM = e, this.options = h, s.length > 2 || "" !== s[0] || "" !== s[1] ? (this._$AH = Array(s.length - 1).fill(new String), this.strings = s) : this._$AH = $d33ef1320595a3ac$export$45b790e32b2810ee;
    }
    _$AI(t, i = this, s, e) {
        const h = this.strings;
        let o = !1;
        if (void 0 === h) t = $d33ef1320595a3ac$var$M(this, t, i, 0), o = !$d33ef1320595a3ac$var$a(t) || t !== this._$AH && t !== $d33ef1320595a3ac$export$9c068ae9cc5db4e8, o && (this._$AH = t);
        else {
            const e = t;
            let n, r;
            for(t = h[0], n = 0; n < h.length - 1; n++)r = $d33ef1320595a3ac$var$M(this, e[s + n], i, n), r === $d33ef1320595a3ac$export$9c068ae9cc5db4e8 && (r = this._$AH[n]), o ||= !$d33ef1320595a3ac$var$a(r) || r !== this._$AH[n], r === $d33ef1320595a3ac$export$45b790e32b2810ee ? t = $d33ef1320595a3ac$export$45b790e32b2810ee : t !== $d33ef1320595a3ac$export$45b790e32b2810ee && (t += (r ?? "") + h[n + 1]), this._$AH[n] = r;
        }
        o && !e && this.j(t);
    }
    j(t) {
        t === $d33ef1320595a3ac$export$45b790e32b2810ee ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t ?? "");
    }
}
class $d33ef1320595a3ac$var$I extends $d33ef1320595a3ac$var$H {
    constructor(){
        super(...arguments), this.type = 3;
    }
    j(t) {
        this.element[this.name] = t === $d33ef1320595a3ac$export$45b790e32b2810ee ? void 0 : t;
    }
}
class $d33ef1320595a3ac$var$L extends $d33ef1320595a3ac$var$H {
    constructor(){
        super(...arguments), this.type = 4;
    }
    j(t) {
        this.element.toggleAttribute(this.name, !!t && t !== $d33ef1320595a3ac$export$45b790e32b2810ee);
    }
}
class $d33ef1320595a3ac$var$z extends $d33ef1320595a3ac$var$H {
    constructor(t, i, s, e, h){
        super(t, i, s, e, h), this.type = 5;
    }
    _$AI(t, i = this) {
        if ((t = $d33ef1320595a3ac$var$M(this, t, i, 0) ?? $d33ef1320595a3ac$export$45b790e32b2810ee) === $d33ef1320595a3ac$export$9c068ae9cc5db4e8) return;
        const s = this._$AH, e = t === $d33ef1320595a3ac$export$45b790e32b2810ee && s !== $d33ef1320595a3ac$export$45b790e32b2810ee || t.capture !== s.capture || t.once !== s.once || t.passive !== s.passive, h = t !== $d33ef1320595a3ac$export$45b790e32b2810ee && (s === $d33ef1320595a3ac$export$45b790e32b2810ee || e);
        e && this.element.removeEventListener(this.name, this, s), h && this.element.addEventListener(this.name, this, t), this._$AH = t;
    }
    handleEvent(t) {
        "function" == typeof this._$AH ? this._$AH.call(this.options?.host ?? this.element, t) : this._$AH.handleEvent(t);
    }
}
class $d33ef1320595a3ac$var$Z {
    constructor(t, i, s){
        this.element = t, this.type = 6, this._$AN = void 0, this._$AM = i, this.options = s;
    }
    get _$AU() {
        return this._$AM._$AU;
    }
    _$AI(t) {
        $d33ef1320595a3ac$var$M(this, t);
    }
}
const $d33ef1320595a3ac$export$8613d1ca9052b22e = {
    M: $d33ef1320595a3ac$var$h,
    P: $d33ef1320595a3ac$var$o,
    A: $d33ef1320595a3ac$var$n,
    C: 1,
    L: $d33ef1320595a3ac$var$N,
    R: $d33ef1320595a3ac$var$R,
    D: $d33ef1320595a3ac$var$d,
    V: $d33ef1320595a3ac$var$M,
    I: $d33ef1320595a3ac$var$k,
    H: $d33ef1320595a3ac$var$H,
    N: $d33ef1320595a3ac$var$L,
    U: $d33ef1320595a3ac$var$z,
    B: $d33ef1320595a3ac$var$I,
    F: $d33ef1320595a3ac$var$Z
}, $d33ef1320595a3ac$var$B = $d33ef1320595a3ac$var$t.litHtmlPolyfillSupport;
$d33ef1320595a3ac$var$B?.($d33ef1320595a3ac$var$S, $d33ef1320595a3ac$var$k), ($d33ef1320595a3ac$var$t.litHtmlVersions ??= []).push("3.3.2");
const $d33ef1320595a3ac$export$b3890eb0ae9dca99 = (t, i, s)=>{
    const e = s?.renderBefore ?? i;
    let h = e._$litPart$;
    if (void 0 === h) {
        const t = s?.renderBefore ?? null;
        e._$litPart$ = h = new $d33ef1320595a3ac$var$k(i.insertBefore($d33ef1320595a3ac$var$c(), t), t, void 0, s ?? {});
    }
    return h._$AI(t), h;
};




/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */ const $528e4332d1e3099e$var$s = globalThis;
class $528e4332d1e3099e$export$3f2f9f5909897157 extends (0, $375b48187e686ca2$export$c7c07a37856565d) {
    constructor(){
        super(...arguments), this.renderOptions = {
            host: this
        }, this._$Do = void 0;
    }
    createRenderRoot() {
        const t = super.createRenderRoot();
        return this.renderOptions.renderBefore ??= t.firstChild, t;
    }
    update(t) {
        const r = this.render();
        this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t), this._$Do = (0, $d33ef1320595a3ac$export$b3890eb0ae9dca99)(r, this.renderRoot, this.renderOptions);
    }
    connectedCallback() {
        super.connectedCallback(), this._$Do?.setConnected(!0);
    }
    disconnectedCallback() {
        super.disconnectedCallback(), this._$Do?.setConnected(!1);
    }
    render() {
        return 0, $d33ef1320595a3ac$export$9c068ae9cc5db4e8;
    }
}
$528e4332d1e3099e$export$3f2f9f5909897157._$litElement$ = !0, $528e4332d1e3099e$export$3f2f9f5909897157["finalized"] = !0, $528e4332d1e3099e$var$s.litElementHydrateSupport?.({
    LitElement: $528e4332d1e3099e$export$3f2f9f5909897157
});
const $528e4332d1e3099e$var$o = $528e4332d1e3099e$var$s.litElementPolyfillSupport;
$528e4332d1e3099e$var$o?.({
    LitElement: $528e4332d1e3099e$export$3f2f9f5909897157
});
const $528e4332d1e3099e$export$f5c524615a7708d6 = {
    _$AK: (t, e, r)=>{
        t._$AK(e, r);
    },
    _$AL: (t)=>t._$AL
};
($528e4332d1e3099e$var$s.litElementVersions ??= []).push("4.2.2");


/**
 * @license
 * Copyright 2022 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */ const $56239b0c931b817c$export$6acf61af03e62db = !1;




var $43a89528e95f706e$exports = {};
$43a89528e95f706e$exports = ":host {\n  --ps-primary: var(--primary-color, #009ac7);\n  --ps-good: var(--success-color, #43a047);\n  --ps-warn: var(--warning-color, #ffa600);\n  --ps-bad: var(--error-color, #db4437);\n  --ps-off: var(--state-inactive-color, #9e9e9e);\n  --ps-fill: color-mix(in srgb, var(--disabled-color, #bdbdbd) 20%, transparent);\n  --ps-track: color-mix(in srgb, var(--disabled-color, #bdbdbd) 55%, transparent);\n  --ps-radius: var(--ha-card-features-border-radius, var(--ha-border-radius-lg, 12px));\n  --ps-card-bg: var(--ha-card-background, var(--card-background-color, #fff));\n}\n\nha-card {\n  font-family: var(--ha-font-family-body, Roboto, Noto, sans-serif);\n  color: var(--primary-text-color);\n  -webkit-font-smoothing: antialiased;\n  padding-bottom: 12px;\n  overflow: hidden;\n  container-type: inline-size;\n}\n\nbutton {\n  appearance: none;\n  box-sizing: border-box;\n  color: inherit;\n  font: inherit;\n  text-align: start;\n  cursor: pointer;\n  -webkit-tap-highlight-color: transparent;\n  background: none;\n  border: 0;\n  margin: 0;\n  padding: 0;\n}\n\nbutton:focus-visible {\n  outline: 2px solid var(--ps-primary);\n  outline-offset: 1px;\n}\n\nsvg {\n  fill: currentColor;\n  display: block;\n}\n\n.active {\n  --tone: var(--ps-primary);\n}\n\n.good {\n  --tone: var(--ps-good);\n}\n\n.warn {\n  --tone: var(--ps-warn);\n}\n\n.bad {\n  --tone: var(--ps-bad);\n}\n\n.off {\n  --tone: var(--ps-off);\n}\n\n.header-name, .chip-value, .hint-title, .verdict {\n  font-size: var(--ha-font-size-m, 14px);\n  font-weight: var(--ha-font-weight-medium, 500);\n  letter-spacing: .1px;\n  line-height: 20px;\n  display: block;\n}\n\n.header-state, .chip-label, .hint-sub, .sub, .gauge-edges {\n  font-size: var(--ha-font-size-s, 12px);\n  letter-spacing: .4px;\n  color: var(--secondary-text-color);\n  line-height: 16px;\n  display: block;\n}\n\n.header-name, .header-state, .chip-label, .chip-value {\n  text-overflow: ellipsis;\n  white-space: nowrap;\n  overflow: hidden;\n}\n\n.card-header {\n  justify-content: space-between;\n  align-items: center;\n  gap: 8px;\n  padding: 12px 4px 0 12px;\n  display: flex;\n}\n\n.header-main {\n  flex: 1;\n  align-items: center;\n  gap: 14px;\n  min-width: 0;\n  display: flex;\n}\n\n.header-icon {\n  width: 36px;\n  height: 36px;\n  color: var(--tone, var(--ps-off));\n  background: color-mix(in srgb, var(--tone, var(--ps-off)) 20%, transparent);\n  border-radius: 50%;\n  flex: none;\n  justify-content: center;\n  align-items: center;\n  transition: color .18s ease-in-out, background-color .18s ease-in-out;\n  display: flex;\n  position: relative;\n}\n\n.header-icon > svg {\n  width: 24px;\n  height: 24px;\n}\n\n.header-text {\n  border-radius: var(--ps-radius);\n  flex: 1;\n  min-width: 0;\n}\n\n.header-model {\n  font-weight: var(--ha-font-weight-normal, 400);\n  color: var(--secondary-text-color);\n}\n\n.badge {\n  --ps-behind: var(--ha-card-background, var(--card-background-color, #fff));\n  --ps-link: var(--ps-primary);\n  background: color-mix(in srgb, var(--ps-link) 18%, var(--ps-behind));\n  width: 16px;\n  height: 16px;\n  color: var(--ps-link);\n  box-shadow: 0 0 0 1.5px var(--ps-behind);\n  top: -3px;\n  border-radius: 8px;\n  justify-content: center;\n  align-items: center;\n  transition: color .28s ease-in-out, background-color .28s ease-in-out;\n  display: flex;\n  position: absolute;\n  inset-inline-end: -6px;\n}\n\n.badge.bridge {\n  top: auto;\n  bottom: -3px;\n}\n\n.badge.off {\n  --ps-link: var(--ps-off);\n}\n\n.badge svg {\n  width: 12px;\n  height: 12px;\n}\n\n.icon-btn {\n  width: 36px;\n  height: 36px;\n  color: var(--secondary-text-color);\n  border-radius: 50%;\n  flex: none;\n  justify-content: center;\n  align-items: center;\n  display: flex;\n}\n\n.icon-btn:hover {\n  color: var(--primary-text-color);\n}\n\n.icon-btn svg {\n  width: 20px;\n  height: 20px;\n}\n\n.chips-row {\n  gap: 8px;\n  padding: 12px 12px 0;\n  display: flex;\n}\n\n.chip {\n  border-radius: var(--ps-radius);\n  background: var(--ps-fill);\n  flex: auto;\n  align-items: center;\n  gap: 6px;\n  min-width: 0;\n  padding: 8px;\n  display: flex;\n}\n\n.chip.alert {\n  background: color-mix(in srgb, var(--ps-bad) 20%, transparent);\n}\n\n.chip.alert .chip-label {\n  color: var(--primary-text-color);\n}\n\n.chip-text {\n  min-width: 0;\n}\n\n.chip-value {\n  font-variant-numeric: tabular-nums;\n}\n\n.chip-icon {\n  color: var(--tone);\n  flex: none;\n}\n\n.chip-icon svg {\n  width: 24px;\n  height: 24px;\n}\n\n.level-rest {\n  fill: var(--ps-track);\n}\n\n.hints {\n  flex-direction: column;\n  gap: 8px;\n  padding: 12px 12px 0;\n  display: flex;\n}\n\n.hint {\n  box-sizing: border-box;\n  border-radius: var(--ps-radius);\n  background: var(--ps-fill);\n  align-items: center;\n  min-height: 56px;\n  display: flex;\n}\n\n.hint:is(.good, .warn, .bad) {\n  background: color-mix(in srgb, var(--tone) 16%, transparent);\n}\n\n.hint-main {\n  border-radius: inherit;\n  flex: 1;\n  align-items: center;\n  gap: 12px;\n  min-width: 0;\n  padding: 10px 12px;\n  display: flex;\n}\n\n.hint-icon {\n  color: var(--tone, var(--secondary-text-color));\n  flex: none;\n}\n\n.hint-icon svg {\n  width: 28px;\n  height: 28px;\n}\n\n.hint-text {\n  min-width: 0;\n}\n\n.hint .icon-btn {\n  margin-inline-end: 4px;\n}\n\n.device {\n  border-radius: var(--ps-radius);\n  justify-content: center;\n  align-items: center;\n  gap: 28px;\n  width: calc(100% - 24px);\n  margin: 16px 12px 4px;\n  display: flex;\n}\n\n.device > svg {\n  flex: none;\n  width: 85px;\n  height: 190px;\n}\n\n.device-level {\n  fill: var(--tone);\n  transition: y 1s;\n}\n\n.device-surface {\n  stroke: color-mix(in srgb, var(--tone) 50%, #fff);\n  stroke-width: 4px;\n}\n\n.symbol {\n  opacity: .35;\n}\n\n.symbol.lit {\n  opacity: 1;\n}\n\n.device-value {\n  letter-spacing: -1px;\n  font-variant-numeric: tabular-nums;\n  font-size: 56px;\n  line-height: 60px;\n  display: block;\n}\n\n.device-unit {\n  font-size: 16px;\n  font-weight: var(--ha-font-weight-medium, 500);\n  line-height: 22px;\n  display: block;\n}\n\n.last {\n  border-radius: var(--ps-radius);\n  background: var(--ps-fill);\n  width: calc(100% - 24px);\n  margin: 12px 12px 0;\n  padding: 12px;\n  display: block;\n}\n\n.last-head {\n  justify-content: space-between;\n  align-items: baseline;\n  gap: 8px;\n  display: flex;\n}\n\n.last-head .sub {\n  white-space: nowrap;\n}\n\n.course {\n  background: var(--ps-track);\n  border-radius: 7px;\n  height: 14px;\n  margin: 10px 0 8px;\n  display: flex;\n  overflow: hidden;\n}\n\n.course span {\n  background: var(--tone, transparent);\n  flex-basis: 0;\n}\n\n.shares {\n  font-size: var(--ha-font-size-s, 12px);\n  letter-spacing: .2px;\n  color: var(--secondary-text-color);\n  flex-wrap: wrap;\n  gap: 4px 14px;\n  line-height: 16px;\n  display: flex;\n}\n\n.share {\n  white-space: nowrap;\n  align-items: center;\n  gap: 5px;\n  display: flex;\n}\n\n.share:before {\n  content: \"\";\n  background: var(--tone);\n  border-radius: 4px;\n  width: 8px;\n  height: 8px;\n}\n\n.gauge {\n  border-radius: var(--ps-radius);\n  width: 280px;\n  max-width: calc(100% - 24px);\n  margin: 20px auto 0;\n  display: block;\n  position: relative;\n}\n\n.gauge > svg {\n  width: 100%;\n  height: auto;\n}\n\n.zone {\n  fill: none;\n  stroke: var(--tone);\n  stroke-width: 18px;\n  opacity: .28;\n  transition: opacity .3s ease-in-out;\n}\n\n.zone.current {\n  opacity: 1;\n}\n\n.mark-edge {\n  fill: var(--ps-card-bg);\n}\n\n.mark {\n  fill: var(--tone);\n}\n\n.gauge-center {\n  text-align: center;\n  position: absolute;\n  inset: 38% 50px auto;\n}\n\n.verdict {\n  color: var(--primary-text-color);\n}\n\n.verdict:is(.good, .warn, .bad, .active) {\n  color: color-mix(in srgb, var(--tone) 65%, var(--primary-text-color));\n}\n\n.time {\n  font-variant-numeric: tabular-nums;\n  font-size: 40px;\n  line-height: 48px;\n  display: block;\n}\n\n.gauge-edges {\n  justify-content: space-between;\n  display: flex;\n}\n\n.gauge-edges span {\n  text-align: center;\n  min-width: 56px;\n}\n\n.time-only {\n  text-align: center;\n  padding: 32px 12px 24px;\n}\n\n.spacer {\n  height: 8px;\n}\n\n.big {\n  font-variant-numeric: tabular-nums;\n  font-size: 32px;\n  line-height: 40px;\n  display: block;\n}\n\n.charging {\n  border-radius: var(--ps-radius);\n  flex-direction: column;\n  align-items: center;\n  margin: 28px auto 12px;\n  display: flex;\n}\n\n.cell {\n  width: 200px;\n  height: 100px;\n  margin-bottom: 10px;\n  display: block;\n  position: relative;\n}\n\n.cell-body {\n  background: var(--ps-track);\n  border-radius: 20px;\n  position: absolute;\n  inset: 0 16px 0 0;\n  overflow: hidden;\n}\n\n.cell-cap {\n  background: var(--ps-track);\n  border-radius: 0 6px 6px 0;\n  width: 10px;\n  height: 36%;\n  position: absolute;\n  top: 32%;\n  right: 2px;\n}\n\n.cell-fill {\n  background: var(--ps-good);\n  transition: width 1s;\n  position: absolute;\n  inset: 0 auto 0 -3.5px;\n}\n\n.wave {\n  width: 14px;\n  position: absolute;\n  top: 0;\n  bottom: 0;\n  right: -14px;\n  overflow: hidden;\n}\n\n.wave svg {\n  width: 14px;\n  height: 200%;\n  fill: var(--ps-good);\n  margin-inline-start: -.5px;\n  animation: 2s linear infinite wave;\n}\n\n@keyframes wave {\n  to {\n    transform: translateY(-50%);\n  }\n}\n\n.full .cell-fill {\n  left: 0;\n}\n\n.full .wave, .full .bubble {\n  display: none;\n}\n\n.bubble {\n  opacity: 0;\n  background: #ffffffb3;\n  border-radius: 50%;\n  animation: linear infinite both bubble;\n  position: absolute;\n}\n\n@keyframes bubble {\n  0% {\n    opacity: .8;\n    transform: translateX(0)scale(1);\n  }\n\n  100% {\n    opacity: 0;\n    transform: translateX(60px)translateY(-10px)scale(.3);\n  }\n}\n\n.bolt {\n  color: #fff;\n  position: absolute;\n  top: 50%;\n  left: 50%;\n  transform: translate(-50%, -50%);\n}\n\n.bolt svg {\n  filter: drop-shadow(0 1px 2px #00000059);\n  width: 36px;\n  height: 36px;\n  animation: 2s ease-in-out infinite bolt;\n}\n\n.full .bolt svg {\n  animation: none;\n}\n\n@keyframes bolt {\n  0%, 100% {\n    opacity: .8;\n    transform: scale(1);\n  }\n\n  50% {\n    opacity: 1;\n    transform: scale(1.08);\n  }\n}\n\n.cleaning {\n  border-radius: var(--ps-radius);\n  width: 176px;\n  margin: 24px auto 8px;\n  display: block;\n  position: relative;\n}\n\n.ring {\n  fill: none;\n  stroke: var(--ps-track);\n  stroke-width: 12px;\n  stroke-linecap: round;\n}\n\n.ring.done {\n  stroke: var(--ps-primary);\n  animation: 2.5s ease-in-out infinite pulse;\n}\n\n@keyframes pulse {\n  50% {\n    opacity: .7;\n  }\n}\n\n.cleaning-center {\n  flex-direction: column;\n  align-items: center;\n  display: flex;\n  position: absolute;\n  inset: 42px 0 auto;\n}\n\n.cleaning-center svg {\n  width: 26px;\n  height: 26px;\n  color: var(--ps-primary);\n}\n\n.connecting {\n  height: 150px;\n  color: var(--ps-primary);\n  justify-content: center;\n  align-items: center;\n  display: flex;\n  position: relative;\n  overflow: hidden;\n}\n\n.connecting svg {\n  width: 48px;\n  height: 48px;\n}\n\n.connecting-ring {\n  border: 2px solid var(--ps-primary);\n  opacity: 0;\n  border-radius: 50%;\n  width: 64px;\n  height: 64px;\n  animation: 3s ease-out infinite connecting;\n  position: absolute;\n}\n\n.connecting-ring:nth-child(2) {\n  animation-delay: 1s;\n}\n\n.connecting-ring:nth-child(3) {\n  animation-delay: 2s;\n}\n\n@keyframes connecting {\n  0% {\n    opacity: .6;\n    transform: scale(1);\n  }\n\n  100% {\n    opacity: 0;\n    transform: scale(2.4);\n  }\n}\n\n.unavailable {\n  text-align: center;\n  color: var(--secondary-text-color);\n  padding: 20px 20px 8px;\n}\n\n@container (width <= 340px) {\n  .chips-row {\n    gap: 6px;\n  }\n\n  .chip {\n    flex-direction: column;\n    gap: 2px;\n    padding: 8px 4px;\n  }\n\n  .chip-text {\n    text-align: center;\n    max-width: 100%;\n  }\n\n  .device {\n    gap: 16px;\n  }\n\n  .gauge-center {\n    inset-inline: 40px;\n  }\n\n  .time {\n    font-size: 34px;\n    line-height: 40px;\n  }\n}\n\n@media (prefers-reduced-motion: reduce) {\n  .wave svg, .bolt svg, .ring.done {\n    animation: none;\n  }\n\n  .bubble {\n    display: none;\n  }\n\n  .connecting-ring {\n    opacity: .3;\n    animation: none;\n  }\n\n  .cell-fill, .device-level {\n    transition: none;\n  }\n}\n";


var $76eee68ef692a3c3$exports = {};
$76eee68ef692a3c3$exports = JSON.parse('{"chip_battery":"Battery","chip_head":"Shaver head","chip_blade":"Blade","chip_clean":"Cleanings","chip_mode":"Mode","state_standby":"Ready","state_connecting":"Connecting\u2026","state_shaving":"Shaving","state_charging":"Charging","state_full":"Fully charged","state_cleaning":"Cleaning","state_locked":"Locked","ready_shaves":"Enough for about {n} shaves","ready_shaves_one":"Enough for about 1 shave","ready_empty":"Battery almost empty","ready_plain":"Ready","last_today":"Last used today","last_yesterday":"Last used yesterday","last_days":"Last used {n} days ago","last_shave":"Last shave","when_today":"today","when_yesterday":"yesterday","when_days":"{n} days ago","device_lasts":"Battery lasts for about","device_battery":"Battery","device_shave":"shave","device_shaves":"shaves","course_speed_optimal":"Good speed","locked_title":"Travel lock is on","locked_sub":"The device cannot be switched on","cartridge_low":"Cleaning cartridge almost empty","cartridge_empty":"Cleaning cartridge empty","cartridge_left":"Cleanings left: {n}","cartridge_confirm":"Cartridge replaced?","cartridge_confirm_sub":"Set the counter back to 30","cartridge_reset":"Reset cartridge","cancel":"Cancel","cleaning_label":"Cleaning","gauge_low":"Light","gauge_high":"Firm","gauge_slow":"Slow","gauge_fast":"Fast","pressure_no_contact":"No contact","pressure_too_low":"Too light","pressure_optimal":"Optimal","pressure_too_high":"Too firm","speed_none":"No motion","speed_optimal":"Optimal","speed_too_fast":"Too fast","motion_no_motion":"No motion","motion_small_circle":"Small circles","motion_large_stroke":"Large strokes","motion_small_circle_sub":"Good motion, keep going","motion_large_stroke_sub":"Try smaller circles","motion_no_motion_sub":"Move the device over your skin","mode_sensitive":"Sensitive","mode_regular":"Regular","mode_intense":"Intense","mode_custom":"Custom","mode_foam":"Foam","mode_battery_saving":"Battery saving","load_trimmer":"Trimmer","load_styler":"Styler","load_brush":"Brush","load_precision_trimmer":"Precision trimmer","load_beardstyler":"Beard styler","load_precision_trimmer_or_beardstyler":"Trimmer","load_no_load":"No attachment","link_connected":"Connected","link_disconnected":"Not connected","bridge_connected":"Bridge connected","bridge_disconnected":"Bridge not connected","open_device":"Open device","dismiss":"Dismiss","notif_notification_motor_blocked":"Motor Blocked","notif_notification_clean_reminder":"Cleaning Required","notif_notification_head_replacement":"Replace Shaving Head","notif_notification_battery_overheated":"Battery Overheated","notif_notification_unplug_required":"Unplug Before Use","config_title":"Title (Optional)","config_show_model":"Show model number as subtitle","config_compact":"Compact view","config_select_device":"Please select a Philips Shaver device in the card configuration.","config_no_device":"Please select a device.","default_title":"Philips Shaver","outdated_standalone_active":"An outdated standalone copy of this card is active. Remove the standalone Philips Shaver Card (see Settings \u2192 Repairs) to use the up-to-date version bundled with the integration."}');


var $238d401f28c1db46$exports = {};
$238d401f28c1db46$exports = JSON.parse('{"chip_battery":"Akku","chip_head":"Scherkopf","chip_blade":"Klinge","chip_clean":"Reinigungen","chip_mode":"Modus","state_standby":"Bereit","state_connecting":"Verbinde\u2026","state_shaving":"Rasur l\xe4uft","state_charging":"L\xe4dt","state_full":"Voll geladen","state_cleaning":"Reinigung l\xe4uft","state_locked":"Gesperrt","ready_shaves":"Reicht f\xfcr ca. {n} Rasuren","ready_shaves_one":"Reicht f\xfcr ca. 1 Rasur","ready_empty":"Akku fast leer","ready_plain":"Bereit","last_today":"Zuletzt heute","last_yesterday":"Zuletzt gestern","last_days":"Zuletzt vor {n} Tagen","last_shave":"Letzte Rasur","when_today":"heute","when_yesterday":"gestern","when_days":"vor {n} Tagen","device_lasts":"Akku reicht f\xfcr ca.","device_battery":"Akku","device_shave":"Rasur","device_shaves":"Rasuren","course_speed_optimal":"Tempo optimal","locked_title":"Reisesicherung aktiv","locked_sub":"Ger\xe4t l\xe4sst sich nicht einschalten","cartridge_low":"Reinigungskartusche fast leer","cartridge_empty":"Reinigungskartusche leer","cartridge_left":"\xdcbrige Reinigungen: {n}","cartridge_confirm":"Kartusche gewechselt?","cartridge_confirm_sub":"Z\xe4hler wieder auf 30 setzen","cartridge_reset":"Kartusche zur\xfccksetzen","cancel":"Abbrechen","cleaning_label":"Reinigung","gauge_low":"Leicht","gauge_high":"Fest","gauge_slow":"Langsam","gauge_fast":"Schnell","pressure_no_contact":"Kein Kontakt","pressure_too_low":"Zu leicht","pressure_optimal":"Optimal","pressure_too_high":"Zu fest","speed_none":"Keine Bewegung","speed_optimal":"Optimal","speed_too_fast":"Zu schnell","motion_no_motion":"Keine Bewegung","motion_small_circle":"Kleine Kreise","motion_large_stroke":"Gro\xdfe Z\xfcge","motion_small_circle_sub":"Gute Bewegung, weiter so","motion_large_stroke_sub":"Besser kleine Kreise","motion_no_motion_sub":"Ger\xe4t \xfcber die Haut bewegen","mode_sensitive":"Sensitiv","mode_regular":"Normal","mode_intense":"Intensiv","mode_custom":"Eigener","mode_foam":"Schaum","mode_battery_saving":"Sparmodus","load_trimmer":"Trimmer","load_styler":"Styler","load_brush":"B\xfcrste","load_precision_trimmer":"Pr\xe4zisionstrimmer","load_beardstyler":"Bartstyler","load_precision_trimmer_or_beardstyler":"Trimmer","load_no_load":"Kein Aufsatz","link_connected":"Verbunden","link_disconnected":"Nicht verbunden","bridge_connected":"Bridge verbunden","bridge_disconnected":"Bridge nicht verbunden","open_device":"Ger\xe4t \xf6ffnen","dismiss":"Hinweis ausblenden","notif_notification_motor_blocked":"Motor blockiert","notif_notification_clean_reminder":"Reinigung f\xe4llig","notif_notification_head_replacement":"Scherkopf wechseln","notif_notification_battery_overheated":"Akku \xfcberhitzt","notif_notification_unplug_required":"Ausstecken erforderlich","config_title":"Titel (Optional)","config_show_model":"Modellnummer als Untertitel anzeigen","config_compact":"Kompakte Ansicht","config_select_device":"Bitte w\xe4hle einen Philips Shaver in der Kartenkonfiguration.","config_no_device":"Bitte w\xe4hle ein Ger\xe4t.","default_title":"Philips Shaver","outdated_standalone_active":"Eine veraltete separate Kopie dieser Karte ist aktiv. Entferne die separate Philips Shaver Card (siehe Einstellungen \u2192 Reparaturen), um die aktuelle, mit der Integration gelieferte Version zu nutzen."}');


const $d8078e452c66bdbe$var$LOCALES = {
    en: (/*@__PURE__*/$parcel$interopDefault($76eee68ef692a3c3$exports)),
    de: (/*@__PURE__*/$parcel$interopDefault($238d401f28c1db46$exports))
};
// Static contexts (setConfig before hass is set, the config form callbacks)
// have no hass of their own; fall back to the one of the HA frontend.
function $d8078e452c66bdbe$var$resolveLanguage(hass) {
    const h = hass || document.querySelector('home-assistant')?.hass;
    return h?.locale?.language || h?.language || 'en';
}
function $d8078e452c66bdbe$export$625550452a3fa3ec(hass, key) {
    const locale = $d8078e452c66bdbe$var$LOCALES[$d8078e452c66bdbe$var$resolveLanguage(hass)] || $d8078e452c66bdbe$var$LOCALES.en;
    return locale[key] || $d8078e452c66bdbe$var$LOCALES.en[key] || key;
}


/**
 * The drawings of the devices, with the battery level on their display.
 */ 
const $94d70463f8d699a9$var$PANEL = {
    shaver: {
        path: "M740 262q48 0 50 40 0 60-8 114l-10 110q-4 30-32 30t-32-30l-10-110q-8-54-8-114 2-40 50-40z",
        top: 262
    },
    oneblade: {
        path: "M724 330h32q18 0 18 18l-3 172q-1 24-22 24h-18q-21 0-22-24l-3-172q0-18 18-18z",
        top: 330
    }
};
const $94d70463f8d699a9$var$SHAVER = (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
  <path d="M690 192h100l8 46H682z" fill="#1a1d33"/><path d="M688 204h104M686 217h108" stroke="#4a5080" stroke-width="4"/>
  <path d="M640 116q2 40 34 66 20 18 66 18t66-18q32-26 34-66l-50-30H690z" fill="#343a5e"/>
  <path d="M664 166q30 24 76 24t76-24" fill="none" stroke="#5b638f" stroke-width="4"/>
  <g transform="rotate(-24 684 104)"><path d="M634 98v16a50 27 0 0 0 100 0V98z" fill="#1a1d33"/><ellipse cx="684" cy="98" rx="50" ry="27" fill="#dfe3f7"/><ellipse cx="684" cy="98" rx="38" ry="19" fill="none" stroke="#4a5080" stroke-width="7" stroke-dasharray="3 4"/><ellipse cx="684" cy="98" rx="21" ry="10" fill="#8d95c4"/></g>
  <g transform="rotate(24 796 104)"><path d="M746 98v16a50 27 0 0 0 100 0V98z" fill="#1a1d33"/><ellipse cx="796" cy="98" rx="50" ry="27" fill="#dfe3f7"/><ellipse cx="796" cy="98" rx="38" ry="19" fill="none" stroke="#4a5080" stroke-width="7" stroke-dasharray="3 4"/><ellipse cx="796" cy="98" rx="21" ry="10" fill="#8d95c4"/></g>
  <path d="M688 128v16a52 34 0 0 0 104 0v-16z" fill="#1a1d33"/><ellipse cx="740" cy="128" rx="52" ry="34" fill="#f3f5ff"/><ellipse cx="740" cy="128" rx="40" ry="25" fill="none" stroke="#4a5080" stroke-width="8" stroke-dasharray="3 4"/><ellipse cx="740" cy="128" rx="23" ry="14" fill="#8d95c4"/>
  <path d="M686 230h108q28 10 30 52 2 60-10 130l-14 120q-6 44-60 44t-60-44l-14-120q-12-70-10-130 2-42 30-52z" fill="#7f8fd6"/>
  <path d="M686 230q-28 10-30 52-2 60 10 130l14 120q3 22 20 34-6-14-8-34l-14-124q-8-70-6-126 1-36 14-52z" fill="#a9b6f0"/>
  <path d="M740 262q48 0 50 40 0 60-8 114l-10 110q-4 30-32 30t-32-30l-10-110q-8-54-8-114 2-40 50-40z" fill="#14172b"/>`;
// Teeth on both sides of the blade, and the scale on its joint.
const $94d70463f8d699a9$var$TEETH = Array.from({
    length: 21
}, (_, i)=>`M${660 + i * 8} 70v36`).join("");
const $94d70463f8d699a9$var$MESH = Array.from({
    length: 18
}, (_, i)=>`M${664 + i * 8} 98l16-20M${664 + i * 8} 78l16 20`).join("");
const $94d70463f8d699a9$var$SCALE = Array.from({
    length: 9
}, (_, i)=>{
    const a = (22 + i * 17) * Math.PI / 180;
    const at = (r)=>`${(740 + r * 1.25 * Math.cos(a)).toFixed(1)} ${(112 + r * Math.sin(a)).toFixed(1)}`;
    return `M${at(28)}L${at(34)}`;
}).join("");
const $94d70463f8d699a9$var$ONEBLADE = (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
  <path d="M686 110h108q2 26-22 42l-8 14h-48l-8-14q-24-16-22-42z" fill="#2b2e35"/>
  <path d="${$94d70463f8d699a9$var$SCALE}" stroke="#c4e03a" stroke-width="2.5" stroke-linecap="round"/>
  <path d="${$94d70463f8d699a9$var$TEETH}" stroke="#c4e03a" stroke-width="4" stroke-linecap="round"/>
  <rect x="652" y="76" width="176" height="24" rx="3" fill="#dfe3e8"/>
  <path d="${$94d70463f8d699a9$var$MESH}" stroke="#8b929b" stroke-width="1.5"/>
  <rect x="648" y="70" width="9" height="36" rx="3" fill="#c4e03a"/>
  <rect x="823" y="70" width="9" height="36" rx="3" fill="#c4e03a"/>
  <path d="M704 160h72q12 6 13 24l3 110-4 236q-2 32-30 32h-36q-28 0-30-32l-4-236 3-110q1-18 13-24z" fill="#4a4e57"/>
  <path d="M704 160q-12 6-13 24l-3 110 4 236q1 20 13 28-5-10-5-30l-3-230z" fill="#6a6f7a"/>
  <path d="M704 160h72q12 6 13 24l3 84q-8 14-10 32-3 16-20 16h-44q-17 0-20-16-2-18-10-32l3-84q1-18 13-24z" fill="#c4e03a"/>
  <path d="M704 160q-12 6-13 24l-3 84q8 14 10 32 1 8 6 12-1-60-3-98 0-34 9-54z" fill="#dcf07a"/>
  <path d="M716 160h48v32q0 10-10 10h-28q-10 0-10-10z" fill="#2b2e35"/>
  <path d="M740 170l9 11h-18zM731 185h18v3h-18z" fill="#c4e03a"/>
  <path d="M714 276h52M715 286h50M717 296h46" stroke="#a5c022" stroke-width="3" stroke-linecap="round"/>
  <path d="${$94d70463f8d699a9$var$PANEL.oneblade.path}" fill="#1d1f25"/>`;
const $94d70463f8d699a9$var$POWER = (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
  <rect x="720" y="342" width="40" height="52" rx="13" fill="#4a4e57" stroke="#1d1f25" stroke-width="3"/>
  <path d="M733 361a11 11 0 1 0 14 0M740 355v12" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>`;
// The power button, and what the shaver's own display can show.
function $94d70463f8d699a9$var$button(cy, r) {
    return (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
    <circle cx="740" cy="${cy}" r="${r}" fill="#cfd5f2"/>
    <circle cx="740" cy="${cy}" r="${r * 0.72}" fill="#262b52"/>
    <circle cx="740" cy="${cy}" r="${r * 0.2}" fill="#aab4ff"/>`;
}
const $94d70463f8d699a9$var$lines = (y, gap)=>(0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
  <path d="M728 ${y}h24M728 ${y + gap}h24M728 ${y + 2 * gap}h24" stroke="#fff" stroke-width="4" stroke-linecap="round"/>`;
function $94d70463f8d699a9$var$symbols(locked, clean) {
    return (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
    <g class="symbol ${locked ? 'lit' : ''}">
      <path d="M733 402v-6a7 7 0 0 1 14 0v6" fill="none" stroke="#fff" stroke-width="4"/>
      <rect x="729" y="402" width="22" height="16" rx="4" fill="#fff"/>
    </g>
    ${$94d70463f8d699a9$var$lines(436, 13)}
    <path class="symbol ${clean ? 'lit' : ''}" d="M740 494q9 11 9 17a9 9 0 0 1-18 0q0-6 9-17z" fill="#fff"/>`;
}
const $94d70463f8d699a9$export$53db54f65cfa9d2f = "626 58 228 512";
function $94d70463f8d699a9$export$3b21a4060d0b8bf({ oneblade: oneblade, battery: battery, locked: locked, clean: clean }) {
    const panel = oneblade ? $94d70463f8d699a9$var$PANEL.oneblade : $94d70463f8d699a9$var$PANEL.shaver;
    const bottom = oneblade ? 544 : 556;
    const y = bottom - (bottom - panel.top) * Math.max(0, Math.min(100, battery ?? 0)) / 100;
    return (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`
    ${oneblade ? $94d70463f8d699a9$var$ONEBLADE : $94d70463f8d699a9$var$SHAVER}
    <defs><clipPath id="display"><path d="${panel.path}"/></clipPath></defs>
    <g clip-path="url(#display)">
      <rect class="device-level" x="680" y="${y}" width="120" height="${bottom - y}"/>
      <path class="device-surface" d="M680 ${y}h120"/>
    </g>
    ${oneblade ? $94d70463f8d699a9$var$POWER : [
        $94d70463f8d699a9$var$button(326, 29),
        $94d70463f8d699a9$var$symbols(locked, clean)
    ]}`;
}


// The config entries a device belongs to. Newer Home Assistant versions name the
// one entry in `config_entry_id`; the old `config_entries` list goes away in 2027.8.
function $526042493c0ebbd6$export$b332f0650baed53c(device) {
    if (device?.config_entry_id) return [
        device.config_entry_id
    ];
    return device?.config_entries || [];
}


// Written by the release sync script (philips_shaver scripts/sync_card.sh).
const $8ee5ce714273e53b$export$d5e7ce6d07daf10f = "0.38.3";
const $8ee5ce714273e53b$export$9b657414b7dffe40 = "bundled";


// ---------- Entity discovery map: translation_key → local alias ----------
const $8b62e546fdd14731$var$TRANSLATION_KEY_MAP = {
    battery: "battery",
    activity: "activity",
    shaving_time: "shaving_time",
    last_shave: "last_shave",
    head_remaining: "head_remaining",
    pressure: "pressure",
    pressure_state: "pressure_state",
    days_last_used: "days_last_used",
    handle_load_type: "handle_load_type",
    motion_type: "motion_type",
    cleaning_progress: "cleaning_progress",
    cleaning_cycles_remaining: "cleaning_cycles_remaining",
    cartridge_reset: "cartridge_reset",
    charging_status: "charging_status",
    remaining_shaves: "remaining_shaves",
    esp_bridge_alive: "esp_bridge_alive",
    shaver_ble_connected: "shaver_ble_connected",
    shaving_mode: "shaving_mode",
    speed: "speed",
    speed_verdict: "speed_verdict",
    notification_motor_blocked: "notification_motor_blocked",
    notification_clean_reminder: "notification_clean_reminder",
    notification_head_replacement: "notification_head_replacement",
    notification_battery_overheated: "notification_battery_overheated",
    notification_unplug_required: "notification_unplug_required"
};
const $8b62e546fdd14731$var$NOTIFICATIONS = [
    {
        key: "notification_motor_blocked",
        icon: "alert",
        tone: "bad"
    },
    {
        key: "notification_battery_overheated",
        icon: "alert",
        tone: "bad"
    },
    {
        key: "notification_clean_reminder",
        icon: "droplet",
        tone: "warn"
    },
    {
        key: "notification_head_replacement",
        icon: "razor",
        tone: "warn"
    },
    {
        key: "notification_unplug_required",
        icon: "alert",
        tone: "warn"
    }
];
// ---------- Editor labels: config field → translation key ----------
const $8b62e546fdd14731$var$CONFIG_LABEL_KEYS = {
    title: "config_title",
    show_model: "config_show_model",
    compact: "config_compact"
};
// ---------- Gauge ----------
// Limits of the shaver's modes when the integration does not report them.
const $8b62e546fdd14731$var$PRESSURE_LIMITS = {
    base: 500,
    low: 1500,
    high: 4000
};
const $8b62e546fdd14731$var$SPEED_LIMIT = 150;
// How far the scale goes beyond the upper limit. Readings above it stay at the end.
const $8b62e546fdd14731$var$PRESSURE_SCALE = 1.5;
const $8b62e546fdd14731$var$SPEED_SCALE = 1.4;
// Attachments without pressure or motion coaching: only the time is shown.
const $8b62e546fdd14731$var$OTHER_ATTACHMENTS = new Set([
    "trimmer",
    "styler",
    "brush",
    "precision_trimmer",
    "beardstyler",
    "precision_trimmer_or_beardstyler",
    "no_load"
]);
// The course of the last shave: state → color and, where listed, its share.
const $8b62e546fdd14731$var$COURSE = {
    optimal: {
        tone: "good",
        label: "pressure_optimal",
        speedLabel: "course_speed_optimal"
    },
    too_high: {
        tone: "bad",
        label: "pressure_too_high"
    },
    too_fast: {
        tone: "warn",
        label: "speed_too_fast"
    },
    too_low: {
        tone: "active",
        label: "pressure_too_low"
    }
};
// Cleanings left in the cartridge from which the card points it out.
const $8b62e546fdd14731$var$CARTRIDGE_LOW = 3;
function $8b62e546fdd14731$var$pointOn(cx, cy, r, deg) {
    const rad = deg * Math.PI / 180;
    return {
        x: cx + r * Math.cos(rad),
        y: cy + r * Math.sin(rad)
    };
}
function $8b62e546fdd14731$var$arcPath(cx, cy, r, from, to) {
    const p1 = $8b62e546fdd14731$var$pointOn(cx, cy, r, from);
    const p2 = $8b62e546fdd14731$var$pointOn(cx, cy, r, to);
    return `M ${p1.x} ${p1.y} A ${r} ${r} 0 ${to - from > 180 ? 1 : 0} 1 ${p2.x} ${p2.y}`;
}
function $8b62e546fdd14731$export$3203edd9e5edd663(seconds) {
    const s = Math.max(0, Math.round(seconds));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
// Above `ok` all is well, above `low` it is time to think of it.
function $8b62e546fdd14731$var$level(value, ok, low) {
    if (value > ok) return "ok";
    return value > low ? "warn" : "bad";
}
// ---------- SVG Icon paths ----------
const $8b62e546fdd14731$var$ICONS = {
    battery: 'M15.67 4H14V2h-4v2H8.33A1.33 1.33 0 0 0 7 5.33v15.34C7 21.4 7.6 22 8.33 22h7.34c.74 0 1.33-.6 1.33-1.33V5.33C17 4.6 16.4 4 15.67 4z',
    battery_charging: 'M15.67 4H14V2h-4v2H8.33A1.33 1.33 0 0 0 7 5.33v15.34C7 21.4 7.6 22 8.33 22h7.34c.74 0 1.33-.6 1.33-1.33V5.33C17 4.6 16.4 4 15.67 4zM11 20v-5.5H9L13 7v5.5h2z',
    razor: 'M20 8C19.45 8 19 7.55 19 7C19 6.45 19.45 6 20 6V5H4V6C4.55 6 5 6.45 5 7C5 7.55 4.55 8 4 8H2V15H4C4.55 15 5 15.45 5 16C5 16.55 4.55 17 4 17V18H20V17C19.45 17 19 16.55 19 16C19 15.45 19.45 15 20 15H22V8H20M20 12H19V13H17V12H13.41C13.2 12.58 12.65 13 12 13S10.8 12.58 10.59 12H7V13H5V12H4V11H5V10H7V11H10.59C10.8 10.42 11.35 10 12 10S13.2 10.42 13.41 11H17V10H19V11H20V12Z',
    droplet: 'M12 2S6 9.3 6 13.5a6 6 0 0 0 12 0C18 9.3 12 2 12 2z',
    tune: 'M3 17v2h6v-2zM3 5v2h10V5zm10 16v-2h8v-2h-8v-2h-2v6zM7 9v2H3v2h4v2h2V9zm14 4v-2H11v2zm-6-4h2V7h4V5h-4V3h-2z',
    lock: 'M18 8h-1V6a5 5 0 0 0-10 0v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2zm-6 9a2 2 0 1 1 0-4 2 2 0 0 1 0 4zM9 8V6a3 3 0 0 1 6 0v2H9z',
    alert: 'M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z',
    close: 'M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z',
    check: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-2 14.5-4.5-4.5 1.41-1.41L10 13.67l7.09-7.09L18.5 8z',
    circle_motion: 'M12 4V1L8 5l4 4V6a6 6 0 1 1-6 6H4a8 8 0 1 0 8-8z',
    stroke_motion: 'M7 8 3 12l4 4v-3h10v3l4-4-4-4v3H7z',
    hand: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 18a8 8 0 1 1 0-16 8 8 0 0 1 0 16zM8 11h8v2H8z',
    bluetooth: 'M14.88,16.29L13,18.17V14.41M13,5.83L14.88,7.71L13,9.58M17.71,7.71L12,2H11V9.58L6.41,5L5,6.41L10.59,12L5,17.58L6.41,19L11,14.41V22H12L17.71,16.29L13.41,12L17.71,7.71Z',
    bluetooth_off: 'M13,5.83L14.88,7.71L13.28,9.31L14.69,10.72L17.71,7.7L12,2H11V7.03L13,9.03M5.41,4L4,5.41L10.59,12L5,17.59L6.41,19L11,14.41V22H12L16.29,17.71L18.59,20L20,18.59M13,18.17V14.41L14.88,16.29',
    bridge: 'M15,20A1,1 0 0,0 14,19H13V17H17A2,2 0 0,0 19,15V5A2,2 0 0,0 17,3H7A2,2 0 0,0 5,5V15A2,2 0 0,0 7,17H11V19H10A1,1 0 0,0 9,20H2V22H9A1,1 0 0,0 10,23H14A1,1 0 0,0 15,22H22V20H15M7,15V5H17V15H7Z',
    bridge_off: 'M1.04,5.27L5,9.23V15A2,2 0 0,0 7,17H11V19H10A1,1 0 0,0 9,20H2V22H9A1,1 0 0,0 10,23H14A1,1 0 0,0 15,22H17.77L19.77,24L21.04,22.72L2.32,4L1.04,5.27M7,11.23L10.77,15H7V11.23M15,20A1,1 0 0,0 14,19H13V17.23L15.77,20H15M22,20V21.14L20.86,20H22M7,6.14L5.14,4.28C5.43,3.53 6.16,3 7,3H17A2,2 0 0,1 19,5V15C19,15.85 18.47,16.57 17.72,16.86L15.86,15H17V5H7V6.14Z',
    bolt: 'M13 2 3 14h9l-1 8 10-12h-9z',
    shaver: 'M7.5 1h9A4.5 4.5 0 0 1 21 5.5a5.5 5.5 0 0 1-5.5 5.5h-7A5.5 5.5 0 0 1 3 5.5 4.5 4.5 0 0 1 7.5 1zM7.8 3.4a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8zM16.2 3.4a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8zM12 5.6a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8zM8.5 12.5h7l-.6 8a2.5 2.5 0 0 1-2.5 2.5h-.8a2.5 2.5 0 0 1-2.5-2.5z',
    oneblade: 'M6 2h12v2h-1.5l-1 3.5h-7L7.5 4H6zM9.3 8.5h5.4l1 5.5-1 7a2 2 0 0 1-2 1.7h-1.4a2 2 0 0 1-2-1.7l-1-7z'
};
class $8b62e546fdd14731$export$4778d74453ecc150 extends (0, $528e4332d1e3099e$export$3f2f9f5909897157) {
    // ---------- Translation helper ----------
    _t(key) {
        return (0, $d8078e452c66bdbe$export$625550452a3fa3ec)(this._hass, key);
    }
    set hass(hass) {
        this._hass = hass;
        if ((!this._entities || !this._entities.battery) && this.config?.device_id) this._entities = this._findEntities(hass, this.config.device_id);
        // Clear dismissed notifications once the real state catches up
        if (this._dismissed?.size) {
            for (const key of [
                ...this._dismissed
            ])if (this._stateVal(key) !== "on") this._dismissed.delete(key);
        }
        // Timer management
        const activity = this._stateVal("activity", "off");
        if (activity === "shaving") {
            this._startTimer();
            // Between two reports the card counts on by itself.
            const reported = this._numState("shaving_time", 0);
            if (reported !== this._reported) this._elapsed = reported;
            this._reported = reported;
        } else this._stopTimer();
        this.requestUpdate();
    }
    get hass() {
        return this._hass;
    }
    connectedCallback() {
        super.connectedCallback();
    }
    disconnectedCallback() {
        super.disconnectedCallback();
        this._stopTimer();
    }
    setConfig(config) {
        if (!config.device_id) throw new Error((0, $d8078e452c66bdbe$export$625550452a3fa3ec)(this._hass, "config_select_device"));
        this.config = config;
        this._entities = null;
        if (this._hass) this._entities = this._findEntities(this._hass, config.device_id);
    }
    getCardSize() {
        if (!this._hass || !this._entities) return 4;
        const mode = this._view().mode;
        if ([
            "shaving",
            "charging",
            "cleaning"
        ].includes(mode)) return 7;
        return mode === "connecting" || this.config.compact ? 4 : 9;
    }
    getGridOptions() {
        return {
            columns: 12,
            min_columns: 6,
            rows: "auto"
        };
    }
    // ---------- Entity discovery ----------
    _findEntities(hass, deviceId) {
        const allEntities = hass.entities || {};
        const devices = hass.devices || {};
        const found = {};
        const deviceIds = new Set([
            deviceId
        ]);
        const mainDevice = devices[deviceId];
        if (mainDevice) {
            const configEntries = (0, $526042493c0ebbd6$export$b332f0650baed53c)(mainDevice);
            for (const [id, dev] of Object.entries(devices)){
                if (id === deviceId) continue;
                const devEntries = (0, $526042493c0ebbd6$export$b332f0650baed53c)(dev);
                if (configEntries.some((ce)=>devEntries.includes(ce))) deviceIds.add(id);
            }
        }
        for(const entityId in allEntities){
            const entity = allEntities[entityId];
            if (!deviceIds.has(entity.device_id)) continue;
            const tKey = entity.translation_key;
            if (tKey && $8b62e546fdd14731$var$TRANSLATION_KEY_MAP[tKey]) {
                // The mode is read from the select: its attributes carry the limits.
                if (tKey === "shaving_mode" && !entityId.startsWith("select.")) continue;
                found[$8b62e546fdd14731$var$TRANSLATION_KEY_MAP[tKey]] = entity.entity_id;
            }
            const state = hass.states[entity.entity_id];
            if (!found.battery && state?.attributes?.device_class === "battery") found.battery = entity.entity_id;
        }
        return found;
    }
    // ---------- State helpers ----------
    _entity(key) {
        const id = this._entities?.[key];
        return id ? this._hass.states[id] : null;
    }
    _stateVal(key, fallback) {
        const e = this._entity(key);
        if (!e || e.state === "unavailable" || e.state === "unknown") return fallback !== undefined ? fallback : null;
        return e.state;
    }
    _numState(key, fallback = 0) {
        const v = this._stateVal(key);
        if (v === null) return fallback;
        const n = parseFloat(v);
        return isNaN(n) ? fallback : n;
    }
    // ---------- Timer ----------
    _startTimer() {
        if (this._timer) return;
        this._elapsed = this._reported = this._numState("shaving_time", 0);
        this._timer = setInterval(()=>{
            this._elapsed++;
            this.requestUpdate();
        }, 1000);
    }
    _stopTimer() {
        if (this._timer) {
            clearInterval(this._timer);
            this._timer = null;
            this._elapsed = null;
        }
    }
    // ---------- More-info event ----------
    _fireMoreInfo(entityId) {
        if (!entityId) return;
        this.dispatchEvent(new CustomEvent('hass-more-info', {
            bubbles: true,
            composed: true,
            detail: {
                entityId: entityId
            }
        }));
    }
    _navigateToDevice() {
        const deviceId = this.config?.device_id;
        if (!deviceId) return;
        const path = `/config/devices/device/${deviceId}`;
        history.pushState(null, "", path);
        window.dispatchEvent(new CustomEvent("location-changed", {
            detail: {
                replace: false
            }
        }));
    }
    // ---------- Helpers ----------
    get _isOneBlade() {
        return !!this._entities?.speed;
    }
    _path(name) {
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="${$8b62e546fdd14731$var$ICONS[name]}"/></svg>`;
    }
    // An icon filled up to the given percentage; top and bottom are the drawing's edges.
    _levelIcon(name, pct, top, bottom) {
        const y = bottom - (bottom - top) * Math.max(0, Math.min(100, pct)) / 100;
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <defs>${(0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`<clipPath id="level-${name}"><rect x="0" y="${y}" width="24" height="24"/></clipPath>`}</defs>
        <path class="level-rest" fill-rule="evenodd" d="${$8b62e546fdd14731$var$ICONS[name]}"/>
        <path fill-rule="evenodd" d="${$8b62e546fdd14731$var$ICONS[name]}" clip-path="url(#level-${name})"/>
      </svg>`;
    }
    _number(value, digits = 0) {
        const lang = this._hass?.locale?.language || this._hass?.language || "en";
        return new Intl.NumberFormat(lang, {
            maximumFractionDigits: digits
        }).format(value);
    }
    _percent(value) {
        return value === null ? "\u2013" : `${Math.round(value)} %`;
    }
    // The number of cleanings left. Never rounded up: 1.8 is not 2 cleanings.
    _cleanings(value) {
        return value < 10 ? this._number(Math.floor(value * 10) / 10, 1) : this._number(Math.round(value));
    }
    // Attributes of an entity, also while its state is unknown.
    _attr(key, name, fallback) {
        const value = Number(this._entity(key)?.attributes?.[name]);
        return Number.isFinite(value) && value > 0 ? value : fallback;
    }
    // ---------- State ----------
    // What the card shows, worked out once per render.
    _view() {
        const activity = this._stateVal("activity", "off");
        const battery = this._numState("battery", null);
        if (activity === "initializing") // The shaver reconnects many times a day: keep the last values in place.
        return {
            mode: battery === null ? "connecting" : "idle",
            state: "state_connecting"
        };
        if (activity === "charging") {
            const full = this._stateVal("charging_status") === "full_charge";
            return {
                mode: "charging",
                state: full ? "state_full" : "state_charging",
                tone: "good",
                full: full
            };
        }
        if (activity === "cleaning") return {
            mode: "cleaning",
            state: "state_cleaning",
            tone: "active"
        };
        if (activity === "locked") return {
            mode: "locked",
            state: "state_locked"
        };
        if (activity === "shaving") {
            const load = this._stateVal("handle_load_type");
            const attachment = $8b62e546fdd14731$var$OTHER_ATTACHMENTS.has(load) ? load : null;
            // An attachment the shaver cannot name comes without pressure readings.
            const unnamed = load === "undefined" && !this._numState("pressure", 0);
            let coach = null;
            if (this._isOneBlade) coach = "speed";
            else if (this._entities?.pressure_state && !attachment && !unnamed) coach = "pressure";
            const verdict = coach && this._stateVal(coach === "speed" ? "speed_verdict" : "pressure_state");
            const view = {
                mode: "shaving",
                state: "state_shaving",
                tone: "active",
                attachment: attachment,
                coach: coach,
                verdict: verdict
            };
            if (verdict === "too_high") Object.assign(view, {
                state: "pressure_too_high",
                tone: "bad"
            });
            if (verdict === "too_fast") Object.assign(view, {
                state: "speed_too_fast",
                tone: "warn"
            });
            return view;
        }
        return {
            mode: "idle",
            state: "state_standby"
        };
    }
    // ---------- Main render ----------
    render() {
        const hass = this._hass;
        const config = this.config;
        if (!hass || !config || !this._entities) {
            if (hass && config?.device_id) this._entities = this._findEntities(hass, config.device_id);
            if (!this._entities) return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<ha-card><div class="unavailable">${this._t("config_no_device")}</div></ha-card>`;
        }
        const view = this._view();
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <ha-card>
        ${this._renderHeader(view)}
        ${view.mode === "connecting" ? this._renderConnecting() : (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
          ${this._renderChips(view)}
          ${this._renderHints(view)}
          ${this._showsDevice(view) ? (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`${this._renderDevice(view)}${this._renderLastShave()}` : ''}
          ${view.mode === "shaving" ? this._renderShaving(view) : ''}
          ${view.mode === "charging" ? this._renderCharging(view) : ''}
          ${view.mode === "cleaning" ? this._renderCleaning() : ''}
        `}
      </ha-card>
    `;
    }
    // ---------- Header ----------
    _renderHeader(view) {
        const device = this._hass.devices?.[this.config.device_id];
        const model = device?.model || "";
        // Default the header to the device's name (HA user-rename wins, then the
        // integration-provided friendly_name) so the card matches what the device
        // is actually called; fall back to the generic title only when unnamed.
        const name = this.config.title || device?.name_by_user || device?.name || this._t("default_title");
        // "OneBlade QP4530" already says "Philips QP4530".
        const showModel = this.config.show_model !== false && model && !name.toLowerCase().includes(model.split(" ").pop().toLowerCase());
        const openActivity = ()=>this._fireMoreInfo(this._entities?.activity);
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <div class="card-header">
        <div class="header-main">
          <span class="header-icon ${view.tone || ''}">
            ${this._path(this._isOneBlade ? "oneblade" : "shaver")}
            ${this._renderBadge("shaver_ble_connected", "bluetooth", "link")}
            ${this._renderBadge("esp_bridge_alive", "bridge", "bridge")}
          </span>
          <button type="button" class="header-text" @click="${openActivity}">
            <span class="header-name">${name}${showModel ? (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)` <span class="header-model">${model}</span>` : ''}</span>
            <span class="header-state">${this._t(view.state)}</span>
          </button>
        </div>
        <button type="button" class="icon-btn" aria-label="${this._t("open_device")}"
                @click="${()=>this._navigateToDevice()}">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="5" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="12" cy="19" r="1.7"/>
          </svg>
        </button>
      </div>
    `;
    }
    // The link to the shaver at the top of the icon, the ESP32 bridge below it.
    // Off has a crossed-out shape, so the state does not rest on the color alone.
    _renderBadge(key, icon, label) {
        const entity = this._entity(key);
        if (!entity) return '';
        const on = entity.state === "on";
        const text = this._t(`${label}_${on ? "connected" : "disconnected"}`);
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <button type="button" class="badge ${label} ${on ? '' : 'off'}" title="${text}" aria-label="${text}"
              @click="${()=>this._fireMoreInfo(this._entities[key])}">
        ${this._path(on ? icon : `${icon}_off`)}
      </button>`;
    }
    // ---------- Chips ----------
    _renderChips(view) {
        const battery = this._numState("battery", null);
        const head = this._numState("head_remaining", null);
        const cleanings = this._entities?.cleaning_cycles_remaining ? this._numState("cleaning_cycles_remaining", null) : undefined;
        const mode = this._stateVal("shaving_mode");
        const batteryLevel = battery === null ? "off" : $8b62e546fdd14731$var$level(battery, 50, 20);
        const headLevel = head === null ? "off" : $8b62e546fdd14731$var$level(head, 30, 15);
        const chips = [
            {
                key: "battery",
                label: "chip_battery",
                value: this._percent(battery),
                tone: view.mode === "charging" || batteryLevel === "ok" ? "good" : batteryLevel,
                alert: batteryLevel === "bad" && view.mode !== "charging",
                icon: view.mode === "charging" ? this._path("battery_charging") : this._levelIcon("battery", battery ?? 0, 2, 22)
            },
            {
                key: "head_remaining",
                label: this._isOneBlade ? "chip_blade" : "chip_head",
                value: this._percent(head),
                tone: headLevel === "ok" ? "active" : headLevel,
                alert: headLevel === "bad",
                icon: this._levelIcon("razor", head ?? 0, 5, 18)
            }
        ];
        // While shaving the mode matters, not the cartridge.
        if (view.mode === "shaving" && mode) chips.push({
            key: "shaving_mode",
            label: "chip_mode",
            value: this._t(`mode_${mode}`),
            tone: "active",
            icon: this._path("tune")
        });
        else if (cleanings !== undefined) {
            const cleaningLevel = cleanings === null ? "off" : $8b62e546fdd14731$var$level(cleanings, 15, 5);
            chips.push({
                key: "cleaning_cycles_remaining",
                label: "chip_clean",
                value: cleanings === null ? "\u2013" : this._cleanings(cleanings),
                tone: cleaningLevel === "ok" ? "active" : cleaningLevel,
                alert: cleaningLevel === "bad",
                icon: this._path("droplet")
            });
        }
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <div class="chips-row">
        ${chips.map((c)=>(0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
          <button type="button" class="chip ${c.alert ? 'alert' : ''}"
                  @click="${()=>this._fireMoreInfo(this._entities?.[c.key])}">
            <span class="chip-icon ${c.tone}">${c.icon}</span>
            <span class="chip-text">
              <span class="chip-label">${this._t(c.label)}</span>
              <span class="chip-value">${c.value}</span>
            </span>
          </button>
        `)}
      </div>
    `;
    }
    // ---------- Hints: what the shaver reports, or that it is ready ----------
    _renderHints(view) {
        const active = $8b62e546fdd14731$var$NOTIFICATIONS.filter((n)=>this._stateVal(n.key) === "on" && !this._dismissed?.has(n.key));
        const rows = active.map((n)=>({
                icon: n.icon,
                tone: n.tone,
                title: this._t("notif_" + n.key),
                entity: n.key,
                actions: [
                    {
                        icon: "close",
                        label: "dismiss",
                        run: ()=>this._clearNotification(n.key)
                    }
                ]
            }));
        if (view.mode === "locked") rows.unshift({
            icon: "lock",
            title: this._t("locked_title"),
            sub: this._t("locked_sub"),
            entity: "activity"
        });
        if (view.mode === "idle") {
            const cleanings = this._numState("cleaning_cycles_remaining", null);
            if (cleanings !== null && cleanings < $8b62e546fdd14731$var$CARTRIDGE_LOW) rows.push(this._cartridgeRow(cleanings));
            if (this.config.compact) {
                const ready = this._readyRow();
                if (!rows.length) rows.push(ready);
                else if (!rows[0].sub && rows[0].tone !== "bad") rows[0].sub = ready.title;
            }
        }
        if (!rows.length) return '';
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<div class="hints">${rows.map((row)=>this._renderHint(row))}</div>`;
    }
    // The old count cannot be brought back, so the row asks before the reset.
    _cartridgeRow(cleanings) {
        const row = {
            icon: "droplet",
            tone: "warn",
            entity: "cleaning_cycles_remaining"
        };
        const button = this._entity("cartridge_reset");
        const canReset = button && button.state !== "unavailable";
        if (canReset && this._confirmCartridge) return {
            ...row,
            title: this._t("cartridge_confirm"),
            sub: this._t("cartridge_confirm_sub"),
            actions: [
                {
                    icon: "check",
                    label: "cartridge_reset",
                    run: ()=>this._resetCartridge()
                },
                {
                    icon: "close",
                    label: "cancel",
                    run: ()=>this._askCartridge(false)
                }
            ]
        };
        return {
            ...row,
            title: this._t(cleanings < 1 ? "cartridge_empty" : "cartridge_low"),
            sub: this._t("cartridge_left").replace("{n}", this._cleanings(cleanings)),
            actions: canReset ? [
                {
                    icon: "circle_motion",
                    label: "cartridge_reset",
                    run: ()=>this._askCartridge(true)
                }
            ] : []
        };
    }
    // An unanswered question goes away by itself, for cards on a wall display.
    _askCartridge(ask) {
        clearTimeout(this._confirmTimer);
        if (ask) this._confirmTimer = setTimeout(()=>this._askCartridge(false), 15000);
        this._confirmCartridge = ask;
        this.requestUpdate();
    }
    _resetCartridge() {
        this._askCartridge(false);
        this._hass.callService("button", "press", {
            entity_id: this._entities.cartridge_reset
        });
    }
    _readyRow() {
        const battery = this._numState("battery", null);
        const shaves = this._numState("remaining_shaves", null);
        const low = battery !== null && battery <= 20;
        let title = this._t("ready_plain");
        if (shaves !== null) {
            if (shaves < 1) title = this._t("ready_empty");
            else if (shaves < 2) title = this._t("ready_shaves_one");
            else title = this._t("ready_shaves").replace("{n}", this._number(shaves));
        } else if (low) title = this._t("ready_empty");
        const warn = low || shaves !== null && shaves < 1;
        return {
            title: title,
            sub: this._lastShave(),
            entity: this._entities?.remaining_shaves ? "remaining_shaves" : "battery",
            icon: warn ? "battery" : "check",
            tone: warn ? "warn" : battery === null ? undefined : "good"
        };
    }
    // When the last shave was, how long it took and, if recorded, its course.
    // Without a record the shaver's own counters have to do; they lag behind.
    _lastShaveData() {
        const ended = new Date(this._stateVal("last_shave") ?? NaN);
        if (isNaN(ended)) return {
            days: this._numState("days_last_used", null),
            seconds: this._numState("shaving_time", 0),
            segments: []
        };
        const midnight = (date)=>new Date(date.getFullYear(), date.getMonth(), date.getDate());
        const { duration: duration, segments: segments } = this._entity("last_shave").attributes;
        return {
            // Rounded: a day with a clock change is not 24 hours long.
            days: Math.max(0, Math.round((midnight(new Date()) - midnight(ended)) / 86400000)),
            seconds: duration || 0,
            segments: Array.isArray(segments) ? segments : []
        };
    }
    _when(days, prefix) {
        if (days === null) return null;
        if (days === 0) return this._t(`${prefix}_today`);
        if (days === 1) return this._t(`${prefix}_yesterday`);
        return this._t(`${prefix}_days`).replace("{n}", this._number(days));
    }
    // "Last used 3 days ago · 4:12", with whatever of it is known.
    _lastShave() {
        const { days: days, seconds: seconds } = this._lastShaveData();
        const when = this._when(days, "last");
        if (!when && !seconds) return null;
        return [
            when || this._t("last_shave"),
            seconds ? $8b62e546fdd14731$export$3203edd9e5edd663(seconds) : null
        ].filter(Boolean).join(" \xb7 ");
    }
    _renderHint({ icon: icon, tone: tone, title: title, sub: sub, entity: entity, actions: actions = [] }) {
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <div class="hint ${tone || ''}">
        <button type="button" class="hint-main" @click="${()=>this._fireMoreInfo(this._entities?.[entity])}">
          <span class="hint-icon">${this._path(icon)}</span>
          <span class="hint-text">
            <span class="hint-title">${title}</span>
            ${sub ? (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<span class="hint-sub">${sub}</span>` : ''}
          </span>
        </button>
        ${actions.map((action)=>(0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
          <button type="button" class="icon-btn" title="${this._t(action.label)}" aria-label="${this._t(action.label)}" @click="${action.run}">
            ${this._path(action.icon)}
          </button>`)}
      </div>
    `;
    }
    // ---------- Not in use: the device and the last shave ----------
    _showsDevice(view) {
        return !this.config.compact && (view.mode === "idle" || view.mode === "locked");
    }
    _renderDevice(view) {
        const battery = this._numState("battery", null);
        const shaves = this._numState("remaining_shaves", null);
        let text = {
            label: "device_battery",
            value: this._percent(battery)
        };
        if (shaves !== null) {
            const few = shaves < 2;
            text = {
                label: "device_lasts",
                value: shaves < 1 ? "< 1" : this._number(shaves),
                unit: few ? "device_shave" : "device_shaves"
            };
        }
        const tone = {
            ok: "good",
            warn: "warn",
            bad: "bad"
        }[$8b62e546fdd14731$var$level(battery ?? 0, 50, 20)];
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <button type="button" class="device"
              @click="${()=>this._fireMoreInfo(this._entities?.[shaves === null ? "battery" : "remaining_shaves"])}">
        <svg class="${tone}" viewBox="${0, $94d70463f8d699a9$export$53db54f65cfa9d2f}" aria-hidden="true">
          ${(0, $94d70463f8d699a9$export$3b21a4060d0b8bf)({
            oneblade: this._isOneBlade,
            battery: battery,
            locked: view.mode === "locked",
            clean: this._stateVal("notification_clean_reminder") === "on"
        })}
        </svg>
        <span>
          <span class="sub">${this._t(text.label)}</span>
          <span class="device-value">${text.value}</span>
          ${text.unit ? (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<span class="device-unit">${this._t(text.unit)}</span>` : ''}
        </span>
      </button>
    `;
    }
    _renderLastShave() {
        const { days: days, seconds: seconds, segments: segments } = this._lastShaveData();
        const when = this._when(days, "when");
        if (!when && !seconds) return '';
        const total = segments.reduce((sum, [, s])=>sum + s, 0);
        const known = segments.reduce((sum, [state, s])=>sum + (state === "unknown" ? 0 : s), 0);
        const shares = Object.entries($8b62e546fdd14731$var$COURSE).map(([state, look])=>({
                ...look,
                percent: Math.round(100 * segments.reduce((sum, [of, s])=>sum + (of === state ? s : 0), 0) / known)
            })).filter((share)=>share.percent > 0);
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <button type="button" class="last" @click="${()=>this._fireMoreInfo(this._entities?.last_shave ?? this._entities?.shaving_time)}">
        <span class="last-head">
          <span class="hint-title">${this._t("last_shave")}${seconds ? ` \xb7 ${$8b62e546fdd14731$export$3203edd9e5edd663(seconds)}` : ''}</span>
          <span class="sub">${when}</span>
        </span>
        ${total > 0 ? (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
          <span class="course" aria-hidden="true">
            ${segments.map(([state, s])=>(0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<span class="${$8b62e546fdd14731$var$COURSE[state]?.tone || ''}" style="flex-grow:${s}"></span>`)}
          </span>
          <span class="shares">
            ${shares.map((share)=>(0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
              <span class="share ${share.tone}">${this._t(this._isOneBlade && share.speedLabel || share.label)} ${this._percent(share.percent)}</span>`)}
          </span>` : ''}
      </button>
    `;
    }
    _clearNotification(key) {
        if (!this._hass) return;
        if (!this._dismissed) this._dismissed = new Set();
        this._dismissed.add(key);
        this.requestUpdate();
        const device = this._hass.devices?.[this.config.device_id];
        const entryId = (0, $526042493c0ebbd6$export$b332f0650baed53c)(device)[0];
        this._hass.callService("philips_shaver", "acknowledge_notification", {
            notification: key,
            ...entryId ? {
                entry_id: entryId
            } : {}
        });
    }
    // ---------- Connecting, before the first values ----------
    _renderConnecting() {
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <div class="connecting">
        <span class="connecting-ring"></span>
        <span class="connecting-ring"></span>
        <span class="connecting-ring"></span>
        ${this._path("bluetooth")}
      </div>
    `;
    }
    // ---------- Shaving ----------
    _renderShaving(view) {
        const time = $8b62e546fdd14731$export$3203edd9e5edd663(this._elapsed ?? this._numState("shaving_time", 0));
        if (!view.coach) return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
        <div class="time-only">
          ${view.attachment ? (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<div class="verdict">${this._t(`load_${view.attachment}`)}</div>` : ''}
          <div class="time">${time}</div>
        </div>`;
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      ${view.coach === "speed" ? this._renderSpeed(view, time) : this._renderPressure(view, time)}
      ${view.coach === "pressure" && this._entities?.motion_type ? this._renderMotion() : (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<div class="spacer"></div>`}
    `;
    }
    _renderPressure(view, time) {
        // The limits belong to the mode the shaver is in.
        const base = this._attr("shaving_mode", "pressure_base_value", $8b62e546fdd14731$var$PRESSURE_LIMITS.base);
        const low = this._attr("shaving_mode", "pressure_limit_low", $8b62e546fdd14731$var$PRESSURE_LIMITS.low);
        const high = this._attr("shaving_mode", "pressure_limit_high", $8b62e546fdd14731$var$PRESSURE_LIMITS.high);
        const verdict = view.verdict || "no_contact";
        return this._renderGauge({
            value: this._numState("pressure", 0),
            max: high * $8b62e546fdd14731$var$PRESSURE_SCALE,
            zones: [
                {
                    to: base,
                    key: "no_contact",
                    tone: "off"
                },
                {
                    to: low,
                    key: "too_low",
                    tone: "active"
                },
                {
                    to: high,
                    key: "optimal",
                    tone: "good"
                },
                {
                    to: high * $8b62e546fdd14731$var$PRESSURE_SCALE,
                    key: "too_high",
                    tone: "bad"
                }
            ],
            verdict: verdict,
            label: this._t(`pressure_${verdict}`),
            time: time,
            edges: [
                "gauge_low",
                "gauge_high"
            ],
            entity: "pressure"
        });
    }
    _renderSpeed(view, time) {
        const limit = this._attr("speed", "threshold_high", $8b62e546fdd14731$var$SPEED_LIMIT);
        const verdict = view.verdict || "none";
        return this._renderGauge({
            value: this._numState("speed", 0),
            max: limit * $8b62e546fdd14731$var$SPEED_SCALE,
            zones: [
                {
                    to: limit,
                    key: "optimal",
                    tone: "good"
                },
                {
                    to: limit * $8b62e546fdd14731$var$SPEED_SCALE,
                    key: "too_fast",
                    tone: "warn"
                }
            ],
            verdict: verdict,
            label: this._t(`speed_${verdict}`),
            time: time,
            edges: [
                "gauge_slow",
                "gauge_fast"
            ],
            entity: "speed"
        });
    }
    // A half circle of zones with a marker on it, the verdict and the time inside.
    _renderGauge({ value: value, max: max, zones: zones, verdict: verdict, label: label, time: time, edges: edges, entity: entity }) {
        const [cx, cy, r] = [
            140,
            134,
            112
        ];
        const angle = (v)=>180 + 180 * Math.max(0, Math.min(1, v / max));
        // The color follows the verdict, the position the reading.
        const tone = zones.find((z)=>z.key === verdict)?.tone || "off";
        const mark = $8b62e546fdd14731$var$pointOn(cx, cy, r, angle(value));
        let from = 0;
        const arcs = zones.map((zone, i)=>{
            const start = angle(from) + (i ? 1.3 : 0);
            const end = angle(zone.to) - (i < zones.length - 1 ? 1.3 : 0);
            from = zone.to;
            return (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`<path class="zone ${zone.tone} ${zone.key === verdict ? 'current' : ''}" d="${$8b62e546fdd14731$var$arcPath(cx, cy, r, start, Math.max(start, end))}"/>`;
        });
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <button type="button" class="gauge" @click="${()=>this._fireMoreInfo(this._entities?.[entity])}">
        <svg viewBox="0 0 280 148" aria-hidden="true">
          ${arcs}
          <circle class="mark-edge" cx="${mark.x}" cy="${mark.y}" r="13"/>
          <circle class="mark ${tone}" cx="${mark.x}" cy="${mark.y}" r="8.5"/>
        </svg>
        <span class="gauge-center">
          <span class="verdict ${tone}">${label}</span>
          <span class="time">${time}</span>
        </span>
        <span class="gauge-edges"><span>${this._t(edges[0])}</span><span>${this._t(edges[1])}</span></span>
      </button>
    `;
    }
    _renderMotion() {
        const motion = this._stateVal("motion_type", "no_motion");
        const look = {
            small_circle: {
                icon: "circle_motion",
                tone: "good"
            },
            large_stroke: {
                icon: "stroke_motion",
                tone: "warn"
            }
        }[motion] || {
            icon: "hand"
        };
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<div class="hints">${this._renderHint({
            ...look,
            title: this._t(`motion_${motion}`),
            sub: this._t(`motion_${motion}_sub`),
            entity: "motion_type"
        })}</div>`;
    }
    // ---------- Charging ----------
    _renderCharging(view) {
        const battery = this._numState("battery", 0);
        const shaves = this._numState("remaining_shaves", null);
        const bubbles = [
            {
                size: 3,
                top: 20,
                left: 15,
                dur: 2.5,
                delay: 0
            },
            {
                size: 5,
                top: 45,
                left: 30,
                dur: 3,
                delay: 0.8
            },
            {
                size: 2,
                top: 65,
                left: 50,
                dur: 2.2,
                delay: 1.5
            },
            {
                size: 4,
                top: 35,
                left: 10,
                dur: 3.5,
                delay: 2
            }
        ];
        let sub = this._t(view.state);
        if (shaves >= 2) sub = this._t("ready_shaves").replace("{n}", this._number(shaves));
        else if (shaves >= 1) sub = this._t("ready_shaves_one");
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <button type="button" class="charging ${view.full || battery >= 100 ? 'full' : ''}"
              @click="${()=>this._fireMoreInfo(this._entities?.battery)}">
        <span class="cell" aria-hidden="true">
          <span class="cell-body">
            <span class="cell-fill" style="width:${battery}%">
              <span class="wave"><svg viewBox="0 0 14 200" preserveAspectRatio="none">
                <path d="M7,0 Q0,12.5 7,25 Q14,37.5 7,50 Q0,62.5 7,75 Q14,87.5 7,100 Q0,112.5 7,125 Q14,137.5 7,150 Q0,162.5 7,175 Q14,187.5 7,200 L0,200 L0,0 Z"/>
              </svg></span>
              ${bubbles.map((b)=>(0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`<span class="bubble" style="width:${b.size}px;height:${b.size}px;top:${b.top}%;left:${b.left}%;animation-duration:${b.dur}s;animation-delay:${b.delay}s"></span>`)}
            </span>
            <span class="bolt">${this._path("bolt")}</span>
          </span>
          <span class="cell-cap"></span>
        </span>
        <span class="big">${this._percent(battery)}</span>
        <span class="sub">${sub}</span>
      </button>
    `;
    }
    // ---------- Cleaning ----------
    _renderCleaning() {
        const progress = Math.max(0, Math.min(100, this._numState("cleaning_progress", 0)));
        const ring = (f)=>$8b62e546fdd14731$var$arcPath(88, 88, 78, 135, 135 + 270 * f);
        return (0, $d33ef1320595a3ac$export$c0bb0b647f701bb5)`
      <button type="button" class="cleaning" @click="${()=>this._fireMoreInfo(this._entities?.cleaning_progress)}">
        <svg viewBox="0 0 176 160" aria-hidden="true">
          <path class="ring" d="${ring(1)}"/>
          ${progress > 0 ? (0, $d33ef1320595a3ac$export$7ed1367e7fa1ad68)`<path class="ring done" d="${ring(progress / 100)}"/>` : ''}
        </svg>
        <span class="cleaning-center">
          ${this._path("droplet")}
          <span class="big">${this._percent(progress)}</span>
          <span class="sub">${this._t("cleaning_label")}</span>
        </span>
      </button>
    `;
    }
    // ---------- Styles ----------
    static get styles() {
        return (0, $06bdd16cbb4a41b3$export$8d80f9cac07cdb3)((0, (/*@__PURE__*/$parcel$interopDefault($43a89528e95f706e$exports))));
    }
    // ---------- Config form ----------
    static getConfigForm() {
        return {
            schema: [
                {
                    name: "title",
                    selector: {
                        text: {}
                    }
                },
                {
                    name: "show_model",
                    selector: {
                        boolean: {}
                    },
                    default: true
                },
                {
                    name: "compact",
                    selector: {
                        boolean: {}
                    },
                    default: false
                },
                {
                    name: "device_id",
                    required: true,
                    selector: {
                        device: {
                            filter: [
                                {
                                    integration: "philips_shaver"
                                }
                            ],
                            entity: [
                                {
                                    domain: "sensor",
                                    device_class: "battery"
                                }
                            ],
                            multiple: false
                        }
                    }
                }
            ],
            // HA ignores schema `label` and passes only `localize` here. It calls
            // this as a method of its form editor element, so `this.hass` is the
            // editor's hass (t() falls back to the global hass otherwise).
            computeLabel (schema) {
                const key = $8b62e546fdd14731$var$CONFIG_LABEL_KEYS[schema.name];
                return key ? (0, $d8078e452c66bdbe$export$625550452a3fa3ec)(this?.hass, key) : undefined;
            }
        };
    }
    static getStubConfig(hass) {
        const entry = Object.values(hass.entities).find((e)=>e.platform === "philips_shaver" && e.translation_key === "battery");
        return {
            device_id: entry ? entry.device_id : ""
        };
    }
}





const $5b8472df96c6a1cc$var$TAG = "philips-shaver-card";
const $5b8472df96c6a1cc$var$BANNER_ID = "philips-shaver-card-outdated-banner";
// Custom elements can only be defined once, so when two copies of the card are
// loaded (bundled with the integration + leftover standalone install) the first
// one wins. If an outdated copy won, this bundled copy patches the winner so
// every rendered card shows a visible hint on top of the console warning and
// the integration's repair issue.
function $5b8472df96c6a1cc$var$markOutdatedCards(WinnerClass) {
    const inject = (card)=>{
        const root = card.renderRoot ?? card.shadowRoot;
        if (!root || root.querySelector(`#${$5b8472df96c6a1cc$var$BANNER_ID}`)) return;
        const haCard = root.querySelector("ha-card");
        if (!haCard) return; // not rendered yet — retry on the next update
        const banner = document.createElement("div");
        banner.id = $5b8472df96c6a1cc$var$BANNER_ID;
        banner.style.cssText = "background:var(--warning-color,#ffa600);color:var(--text-primary-color,#fff);padding:6px 12px;font-size:12px;line-height:1.3;font-weight:500;border-radius:var(--ha-card-border-radius,12px) var(--ha-card-border-radius,12px) 0 0;";
        banner.textContent = `\u{26A0}\u{FE0F} ${(0, $d8078e452c66bdbe$export$625550452a3fa3ec)(card.hass ?? card._hass, "outdated_standalone_active")}`;
        haCard.prepend(banner);
    };
    const origUpdated = WinnerClass.prototype.updated;
    WinnerClass.prototype.updated = function(...args) {
        origUpdated?.apply(this, args);
        try {
            inject(this);
        } catch (e) {
        // Never break the (old) card over a hint.
        }
    };
}
const $5b8472df96c6a1cc$var$winner = customElements.get($5b8472df96c6a1cc$var$TAG);
if ($5b8472df96c6a1cc$var$winner) {
    console.warn(`philips-shaver-card v${(0, $8ee5ce714273e53b$export$d5e7ce6d07daf10f)} [${(0, $8ee5ce714273e53b$export$9b657414b7dffe40)}] was not loaded: ` + "another copy of the card is already registered. The card ships with the " + "Philips Shaver integration \u2014 if the standalone card is still installed " + "(HACS or manual resource), remove it to avoid running an outdated version.");
    if ((0, $8ee5ce714273e53b$export$9b657414b7dffe40) === "bundled" && $5b8472df96c6a1cc$var$winner.CARD_ORIGIN !== "bundled") $5b8472df96c6a1cc$var$markOutdatedCards($5b8472df96c6a1cc$var$winner);
} else {
    // Marker for other copies to recognize which variant won the race.
    (0, $8b62e546fdd14731$export$4778d74453ecc150).CARD_VERSION = (0, $8ee5ce714273e53b$export$d5e7ce6d07daf10f);
    (0, $8b62e546fdd14731$export$4778d74453ecc150).CARD_ORIGIN = (0, $8ee5ce714273e53b$export$9b657414b7dffe40);
    customElements.define($5b8472df96c6a1cc$var$TAG, (0, $8b62e546fdd14731$export$4778d74453ecc150));
    window.customCards = window.customCards || [];
    window.customCards.push({
        type: $5b8472df96c6a1cc$var$TAG,
        name: "Philips Shaver Card",
        description: "Custom card for the Philips Shaver integration with pressure gauge, battery, and diagnostics.",
        preview: true,
        // Card picker suggestion (HA 2026.6+): suggest this card for any
        // philips_shaver entity. The picked entity may sit on a sub-device
        // (e.g. Connection), so normalize to the device owning the battery
        // entity within the same config entry — same shape as getStubConfig.
        getEntitySuggestion: (hass, entityId)=>{
            const entity = hass.entities?.[entityId];
            if (!entity || entity.platform !== "philips_shaver") return null;
            const devices = hass.devices || {};
            const entryIds = (0, $526042493c0ebbd6$export$b332f0650baed53c)(devices[entity.device_id]);
            const main = Object.values(hass.entities).find((e)=>e.platform === "philips_shaver" && e.translation_key === "battery" && (e.device_id === entity.device_id || (0, $526042493c0ebbd6$export$b332f0650baed53c)(devices[e.device_id]).some((ce)=>entryIds.includes(ce))));
            const deviceId = (main ?? entity).device_id;
            // setConfig rejects a falsy device_id — better no suggestion than
            // one whose preview renders an error card.
            return deviceId ? {
                config: {
                    type: `custom:${$5b8472df96c6a1cc$var$TAG}`,
                    device_id: deviceId
                }
            } : null;
        }
    });
    console.info(`%c PHILIPS-SHAVER-CARD %c v${(0, $8ee5ce714273e53b$export$d5e7ce6d07daf10f)} [${(0, $8ee5ce714273e53b$export$9b657414b7dffe40)}] `, "color:#fff;background:#1c1c1c;padding:2px 6px;border-radius:4px 0 0 4px;font-weight:700", "color:#1c1c1c;background:#ffab40;padding:2px 6px;border-radius:0 4px 4px 0;font-weight:700");
}



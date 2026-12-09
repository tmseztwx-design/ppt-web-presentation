(function (global) {
  'use strict';

  const svgNS = 'http://www.w3.org/2000/svg';
  const clamp = value => Math.min(1, Math.max(0, value));
  const between = (progress, start, stop) => clamp((progress - start) / (stop - start));
  const ease = value => value * value * (3 - 2 * value);
  const mix = (from, to, progress) => from + (to - from) * progress;
  const pct = value => value + '%';

  function element(parent, tag, className, text) {
    const node = parent.ownerDocument.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  }

  function svgElement(parent, tag, attributes) {
    const node = parent.ownerDocument.createElementNS(svgNS, tag);
    for (const [key, value] of Object.entries(attributes ?? {})) node.setAttribute(key, value);
    parent.append(node);
    return node;
  }

  function box(node, x, y, width, height) {
    Object.assign(node.style, {left:pct(x), top:pct(y), width:pct(width), height:pct(height)});
  }

  function fade(node, opacity) {
    node.style.opacity = opacity;
    node.style.visibility = opacity > 0 ? 'visible' : 'hidden';
  }

  function svg(stage) {
    return svgElement(stage, 'svg', {viewBox:'0 0 800 450', 'aria-hidden':'true'});
  }

  function draw(path, amount) {
    path.setAttribute('pathLength', '1');
    path.style.strokeDasharray = '1';
    path.style.strokeDashoffset = String(1 - amount);
    path.style.visibility = amount > 0 ? 'visible' : 'hidden';
  }

  function line(svg, d, className = 'pm-line') {
    return svgElement(svg, 'path', {d, class:className, fill:'none'});
  }

  function place(node, x, y) {
    node.style.left = pct(x);
    node.style.top = pct(y);
  }

  function tileFlip(stage, spec) {
    const columns = spec.columns ?? 9;
    const rows = spec.rows ?? 5;
    const tiles = [];
    const width = 100 / columns;
    const height = 100 / rows;
    const limit = Math.hypot(.5,.5);
    stage.classList.add('pm-tile-stage');
    for (let row = 0; row < rows; row++) {
      for (let column = 0; column < columns; column++) {
        const tile = element(stage, 'div', 'pm-tile');
        box(tile, column * width, row * height, width, height);
        tile.setAttribute('aria-hidden','true');
        const plate = element(tile, 'div', 'pm-plate');
        const axis = (row + column) % 3 === 0 ? 'X' : 'Y';
        const sign = (row + column) % 2 ? -1 : 1;
        const distance = Math.hypot((column + .5) / columns - .5, (row + .5) / rows - .50) / limit;
        const stagger = ((row * 29 + column * 13) % 7) * .010;
        const start = .065 + (1 - distance) * .58 + (column / columns) * .085 + stagger;
        function addFace(kind, title, note, rightTitle) {
          const face = element(plate, 'div', 'pm-tile-face ' + kind);
          const canvas = element(face, 'div', 'pm-type-canvas');
          box(canvas, -column * 100, -row * 100, columns * 100, rows * 100);
          const text = element(canvas,'strong','pm-tile-type',title);
          if (rightTitle) {
            text.classList.add('pm-tile-type-left');
            element(canvas,'strong','pm-tile-type pm-tile-type-right',rightTitle);
          }
          if (note) element(canvas,'span','pm-tile-note' + (rightTitle ? ' pm-tile-note-center' : ''),note);
          return face;
        }
        addFace('pm-tile-front', spec.before, spec.beforeNote);
        const back = addFace('pm-tile-back', spec.after, spec.note, spec.afterRight);
        back.style.transform = 'rotate' + axis + '(180deg) translateZ(1px)';
        const edge = element(plate,'i','pm-tile-edge');
        edge.style.transform = axis === 'X' ? 'rotateX(90deg)' : 'rotateY(90deg)';
        tiles.push({plate, axis, sign, start});
      }
    }
    return progress => {
      for (const {plate, axis, sign, start} of tiles) {
        const turn = ease(between(progress, start, start + .21));
        plate.style.transform = 'rotate' + axis + '(' + sign * 180 * turn + 'deg)';
        plate.style.setProperty('--pm-shade', Math.sin(Math.PI * turn).toFixed(4));
      }
    };
  }

  function slantedIndex(stage, spec) {
    const strips = spec.labels.map((label, index) => {
      const strip = element(stage, 'div', 'pm-slant');
      strip.dataset.tone = index % 3;
      element(strip, 'span', 'pm-slant-number', String(index + 1).padStart(2, '0'));
      element(strip, 'strong', 'pm-slant-name', label);
      const detail = index === spec.active
        ? element(strip, 'small', 'pm-slant-detail', spec.detail ?? '章内导览　材料 · 分析 · 小结')
        : null;
      return {strip, detail};
    });
    return progress => {
      const amount = ease(progress);
      let x = 6;
      for (const [i, {strip, detail}] of strips.entries()) {
        const usual = 88 / strips.length;
        const target = i === spec.active ? 53 : 35 / (strips.length - 1);
        const width = mix(usual, target, amount);
        box(strip, x, 17, width, 66);
        x += width;
        if (detail) fade(detail, between(progress, .48, .9));
      }
    };
  }

  function ringHandoff(stage, spec) {
    const ring = element(stage, 'div', 'pm-scene-ring');
    const before = element(stage, 'div', 'pm-ring-scene pm-form-before');
    const after = element(stage, 'div', 'pm-ring-scene pm-form-after');
    const oldTitle = element(stage, 'strong', 'pm-scene-title', spec.before);
    const newTitle = element(stage, 'strong', 'pm-scene-title', spec.after);
    return progress => {
      const amount = ease(progress);
      ring.style.transform = 'rotate(' + (30 + 125 * amount) + 'deg)';
      before.style.transform = 'translateX(' + (-24 * amount) + '%)';
      after.style.transform = 'translateX(' + (24 * (1 - amount)) + '%)';
      fade(before, 1 - between(progress, .30, .59));
      fade(after, between(progress, .42, .73));
      fade(oldTitle, 1 - between(progress, .34, .54));
      fade(newTitle, between(progress, .5, .78));
    };
  }

  function paperCurl(stage, spec) {
    const next = element(stage, 'div', 'pm-paper-full pm-paper-next');
    element(next, 'b', 'pm-paper-label', spec.after);
    const strips = [];
    const count = spec.strips ?? 22;
    for (let i = 0; i < count; i++) {
      const strip = element(stage, 'div', 'pm-paper-strip');
      const face = element(strip, 'div', 'pm-paper-ink');
      const back = element(strip, 'div', 'pm-paper-strip-back');
      face.style.width = pct(count * 100);
      face.style.left = pct(-i * 100);
      element(face, 'b', 'pm-paper-label', spec.before);
      strips.push({strip, face, back});
    }
    return progress => {
      const foldLine = mix(1.14,-.28,ease(progress));
      const stripWidth = 78 / count;
      let cursor = 11;
      for (const [i, {strip, face, back}] of strips.entries()) {
        const fraction = i / count;
        const rolled = between(fraction - foldLine, 0, .26);
        const angle = Math.PI * rolled;
        const projected = stripWidth * Math.max(.055, Math.abs(Math.cos(angle)));
        const shift = Math.sin(angle) * 15;
        box(strip, cursor - (rolled > .5 ? projected : 0), 13 - shift, projected + .07, 74 - shift * .18);
        cursor += projected * Math.cos(angle) / Math.max(.055, Math.abs(Math.cos(angle)));
        strip.style.zIndex = String(1 + Math.round(rolled * 100));
        strip.style.visibility = fraction - foldLine < .29 ? 'visible' : 'hidden';
        strip.style.setProperty('--pm-paper-shade', Math.abs(Math.sin(angle)).toFixed(3));
        face.style.visibility = rolled < .5 && fraction - foldLine < .29 ? 'visible' : 'hidden';
        back.style.visibility = rolled >= .5 && fraction - foldLine < .29 ? 'visible' : 'hidden';
      }
    };
  }

  function sharedObject(stage, spec) {
    const object = element(stage, 'div', 'pm-shared-object', spec.object);
    const before = element(stage, 'strong', 'pm-shared-before', spec.before);
    const after = element(stage, 'strong', 'pm-shared-after', spec.after);
    return progress => {
      const amount = ease(progress);
      place(object, mix(48,23,amount), mix(42,35,amount));
      object.style.transform = 'translate(-50%,-50%) scale(' + mix(1.5,.76,amount) + ')';
      fade(before, 1 - between(progress,.20,.55));
      fade(after, between(progress,.62,.95));
    };
  }

  function diagonalReveal(stage, spec) {
    const old = element(stage, 'div', 'pm-figure pm-figure-quiet', spec.before);
    const next = element(stage, 'div', 'pm-figure pm-figure-color', spec.after);
    return progress => {
      const position = mix(-38,137,ease(progress));
      next.style.clipPath = 'polygon(0 0,' + pct(position) + ' 0,' + pct(position - 35) + ' 100%,0 100%)';
      fade(old, progress < 1 ? 1 : 0);
    };
  }

  function dropOpening(stage, spec) {
    const art = svg(stage);
    const water = svgElement(art,'path',{class:'pm-water'});
    const ripple = svgElement(art,'ellipse',{cx:400, cy:329, class:'pm-ripple', fill:'none'});
    const dots = Array.from({length:72}, (_, i) => svgElement(art,'circle',{r:1+(i%5)*.35,class:'pm-spark'}));
    const drop = element(stage,'div','pm-drop');
    const title = element(stage,'b','pm-opening-title',spec.after);
    stage.classList.add('pm-dark-stage');
    return progress => {
      const gather = ease(between(progress, .07, .29));
      const falling = ease(between(progress, .27, .58));
      const spread = ease(between(progress, .56, .88));
      const dropY = mix(27,73,falling);
      place(drop, 50, dropY);
      fade(drop, between(progress,.13,.25) * (1-between(progress,.55,.62)));
      drop.style.transform = 'translate(-50%,-50%) rotate(45deg) scale(' + mix(1.4,.7,falling) + ')';
      const show = between(progress,.56,.60) * (1-between(progress,.83,.98));
      ripple.setAttribute('rx', 12 + 350 * spread);
      ripple.setAttribute('ry', 4 + 58 * spread);
      fade(ripple, show);
      dots.forEach((dot, index) => {
        const radius = 36 + (index * 31) % 304;
        const theta = index * 2.39996323;
        const side = spec.variant === 'wave' ? .34 : .59;
        const x = mix(mix(400 + radius * Math.cos(theta),400,gather),400 + 1.16*radius*Math.cos(theta+1),spread);
        const y = mix(mix(140 + radius * side * Math.sin(theta),dropY * 4.5,gather),315 - (spec.variant === 'wave' ? radius * .16 : 0) + radius * .29*Math.sin(theta+1),spread);
        dot.setAttribute('cx', x);
        dot.setAttribute('cy', y);
        fade(dot, mix(.85,.20,gather) * (1 - .45*spread) + .24*spread);
      });
      if (spec.variant === 'wave') {
        const crest = 380 - 118*spread;
        water.setAttribute('d','M0 342 Q200 348 331 ' + (342-35*spread) + ' Q420 ' + crest + ' 521 325 Q738 372 800 333 V450 H0 Z');
        fade(water, between(progress,.54,.72));
      }
      fade(title, between(progress,.78,.97));
    };
  }

  function paperCurtain(stage, spec) {
    const before = element(stage,'b','pm-curtain-title',spec.before);
    const after = element(stage,'b','pm-curtain-title',spec.after);
    const sheets = Array.from({length:8}, (_, i) => {
      const sheet = element(stage,'div','pm-sheet');
      sheet.dataset.tone = i % 3;
      sheet.setAttribute('aria-hidden','true');
      return sheet;
    });
    return progress => {
      sheets.forEach((sheet,i) => {
        const right = i >= 4;
        const order = i % 4;
        const amount = ease(between(progress,.04 + order*.055,.70 + order*.048));
        const end = right ? 49 + order * 13 : 39 - order * 13;
        box(sheet,mix(right ? 102 + order * 11 : -16 - order * 11,end,amount),-6,17,112);
        sheet.style.transform = 'skewY(' + mix((right ? -1 : 1) * (6 + order),0,amount) + 'deg)';
      });
      fade(before, 1-between(progress,.37,.66));
      fade(after, between(progress,.80,.97));
    };
  }

  function creditsRoll(stage, spec) {
    stage.classList.add('pm-dark-stage');
    const list = element(stage,'div','pm-credits-window');
    const track = element(list,'ol','pm-credits-track');
    spec.labels.forEach(label => element(track,'li','',label));
    element(stage,'strong','pm-credits-fixed',spec.after);
    return progress => {
      const lower = Math.max(0,track.scrollHeight - list.clientHeight);
      track.style.transform = 'translateY(' + mix(0,-lower,progress) + 'px)';
    };
  }

  function drawLinkFrame(stage, spec) {
    const art = svg(stage);
    const links = [
      [line(art,'M400 103 V142'),.08,.28],
      [line(art,'M400 142 H224 V191'),.29,.53],
      [line(art,'M400 142 H576 V191'),.29,.53],
      [line(art,'M224 257 V306 H400'),.58,.77],
      [line(art,'M576 257 V306 H400'),.58,.77],
      [line(art,'M400 306 V345'),.77,.88]
    ];
    const frames = [[38,8,24,15],[16,42.4,24,14.7],[60,42.4,24,14.7],[38,76.7,24,15]];
    const onset = [0,.47,.47,.84];
    const nodes = frames.map(([x,y,w,h],i) => {
      const rect = svgElement(art,'rect',{x:x*8,y:y*4.5,width:w*8,height:h*4.5,rx:8,class:'pm-line pm-frame-stroke',fill:'none'});
      const label = element(stage,'div','pm-graph-label',spec.labels[i]);
      box(label,x,y,w,h);
      return {rect,label};
    });
    return progress => {
      links.forEach(([path,from,to]) => draw(path,between(progress,from,to)));
      nodes.forEach(({rect,label},index) => {
        draw(rect,index === 0 ? 1 : between(progress,onset[index],onset[index]+.13));
        fade(label,index === 0 ? 1 : between(progress,onset[index]+.06,onset[index]+.15));
      });
    };
  }

  function premiseMoves(stage, spec) {
    const premise = element(stage,'div','pm-premise',spec.before);
    const ideas = element(stage,'div','pm-idea-row');
    const items = spec.labels.map(label => element(ideas,'div','pm-idea',label));
    return progress => {
      const amount = ease(between(progress,.14,.58));
      place(premise,50,mix(54,24,amount));
      premise.style.transform = 'translate(-50%,-50%) scale(' + mix(1.28,.82,amount) + ')';
      items.forEach((item,i) => {
        const appear = between(progress,.52 + i*.1,.72 + i*.1);
        fade(item,appear);
        item.style.transform = 'translateY(' + (1-appear)*24 + 'px)';
      });
    };
  }

  function ladder(stage, spec) {
    const art = svg(stage);
    const arrow = line(art,'M115 286 Q301 77 667 60', 'pm-line pm-arrow');
    const goal = element(stage,'b','pm-ladder-goal',spec.after);
    const steps = spec.labels.map(label => element(stage,'div','pm-ladder-step',label));
    return progress => {
      steps.forEach((step,i) => {
        const amount = ease(between(progress,i*.19,.25 + i*.19));
        const height = (28 + i*15)*amount;
        box(step,9 + i*21,87-height,20,height);
        fade(step,between(amount,.21,.75));
      });
      draw(arrow,between(progress,.61,.95));
      fade(goal,between(progress,.78,1));
    };
  }

  function keywords(stage, spec) {
    const center = element(stage,'b','pm-keyword',spec.after);
    const questions = spec.labels.map(label => element(stage,'div','pm-question',label));
    return progress => {
      const amount = ease(between(progress,.27,.74));
      questions.forEach((q,i) => {
        const spread = 72 / Math.max(1,questions.length-1);
        place(q,mix(14+i*spread,50,amount), mix(i%2 ? 62 : 39,50,amount));
        q.style.transform = 'translate(-50%,-50%) scale(' + mix(1,.73,amount) + ')';
        fade(q,1-between(progress,.59,.78));
      });
      fade(center,between(progress,.68,.91));
    };
  }

  function timeline(stage, spec) {
    const art = svg(stage);
    const track = svgElement(art,'g');
    const labels = spec.labels;
    const vertical = spec.variant === 'vertical';
    const nodes = labels.map((label,i) => {
      const x = vertical ? 256 : 110 + i*220;
      const y = vertical ? 88 + i*141 : [266,222,256,192,220][i%5];
      return {x,y,label};
    });
    const points = nodes.map(({x,y}) => x + ' ' + y);
    const metric = line(track,'M' + points.join(' L'),'pm-line pm-metric');
    const path = line(track,'M' + points.join(' L'));
    const marks = nodes.map(({x,y,label},i) => {
      const badgeY = vertical ? y : y + (i%2 ? 71 : -69);
      const stem = line(track,'M' + x + ' ' + y + ' L' + (vertical ? x+41 : x) + ' ' + badgeY);
      const dot = svgElement(track,'circle',{cx:x,cy:y,r:8,class:'pm-track-dot'});
      const stamp = svgElement(track,'text',{x:vertical ? x+50 : x,y:badgeY + 6,'text-anchor':vertical ? 'start' : 'middle',class:'pm-track-text'});
      stamp.textContent = label;
      return {dot,stamp,stem};
    });
    return progress => {
      const position = progress * Math.max(1,nodes.length-1);
      const focus = vertical ? Math.max(0, position*141 - 118) : Math.max(0,position*220 - 482);
      track.setAttribute('transform','translate(' + (vertical ? 0 : -focus) + ' ' + (vertical ? -focus : 0) + ')');
      metric.style.opacity = '.35';
      draw(path,progress);
      marks.forEach(({dot,stamp,stem},i) => {
        const reveal = i === 0 ? 1 : between(position,i-.22,i+.02);
        fade(dot,reveal);
        fade(stamp,reveal);
        draw(stem,reveal);
      });
    };
  }

  function chartReveal(stage, spec) {
    const plot = element(stage,'div','pm-chart');
    const bars = spec.labels.map((label,i) => {
      const row = element(plot,'div','pm-chart-row');
      element(row,'span','pm-chart-label',label);
      const track = element(row,'div','pm-bar-track');
      const bar = element(track,'div','pm-bar');
      const value = element(row,'b','pm-chart-value',spec.values[i]+'%');
      return {bar,value,percent:spec.values[i]};
    });
    element(plot,'small','pm-axis','0%　　　　　　　　　　　　　　　　　100%');
    return progress => {
      bars.forEach(({bar,value,percent},i) => {
        const amount = ease(between(progress,i*.16,.53+i*.16));
        bar.style.width = pct(percent*amount);
        fade(value,between(amount,.66,.94));
      });
    };
  }

  function arrowsToRing(stage, spec) {
    const art = svg(stage);
    const bands = spec.labels.map((label,i) => {
      const path = line(art,'','pm-ring-segment pm-segment-' + i);
      svgElement(art,'text',{x:0,y:0,class:'pm-ring-caption','text-anchor':'middle'}).textContent = label;
      return {path,label:art.lastElementChild};
    });
    return progress => {
      const morph = ease(between(progress,.38,1));
      bands.forEach(({path,label},index) => {
        const start = -Math.PI/2 + index*2*Math.PI/3 + .085;
        const points = Array.from({length:29},(_,i) => {
          const t = i/28;
          const angle = start + 1.90*t;
          return [
            mix(140+518*t,400+140*Math.cos(angle),morph),
            mix(110+index*112,222+140*Math.sin(angle),morph)
          ].join(' ');
        });
        path.setAttribute('d','M'+points.join(' L'));
        const end = points.at(-1).split(' ').map(Number);
        const prev = points.at(-2).split(' ').map(Number);
        let arrowHead = path.nextElementSibling;
        if (arrowHead.tagName !== 'polygon') {
          arrowHead = svgElement(art,'polygon',{class:'pm-segment-tip pm-segment-' + index});
          art.insertBefore(arrowHead,label);
        }
        const theta = Math.atan2(end[1]-prev[1],end[0]-prev[0]);
        const head = [
          [end[0]+12*Math.cos(theta),end[1]+12*Math.sin(theta)],
          [end[0]-22*Math.cos(theta)-15*Math.sin(theta),end[1]-22*Math.sin(theta)+15*Math.cos(theta)],
          [end[0]-22*Math.cos(theta)+15*Math.sin(theta),end[1]-22*Math.sin(theta)-15*Math.cos(theta)]
        ];
        arrowHead.setAttribute('points',head.map(p=>p.join(',')).join(' '));
        label.setAttribute('x',mix(400,400+99*Math.cos(start+.95),morph));
        label.setAttribute('y',mix(116+index*112,228+99*Math.sin(start+.95),morph));
        fade(path,between(progress,index*.075,.2+index*.075));
        fade(arrowHead,between(progress,index*.075,.2+index*.075));
        fade(label,between(progress,.02+index*.075,.21+index*.075));
      });
    };
  }

  function paperFan(stage,spec) {
    const cards = spec.labels.map(label => element(stage,'div','pm-fan-card',label));
    return progress => {
      const amount = ease(progress);
      cards.forEach((card,index) => {
        const offset = index - (cards.length-1)/2;
        place(card,mix(50 + offset*3,50 + offset*24,amount),mix(57 + Math.abs(offset)*3,53,amount));
        card.style.transform = 'translate(-50%,-50%) rotate(' + mix(offset*11,offset*2,amount) + 'deg)';
      });
    };
  }

  function materialFocus(stage,spec) {
    const covers = spec.labels.map(label => element(stage,'div','pm-fan-card',label));
    const reading = element(stage,'article','pm-reading',spec.after);
    const close = element(reading,'button','pm-close','收起');
    close.type = 'button';
    close.addEventListener('click',() => stage.dispatchEvent(new CustomEvent('ppt-motion-request',{detail:{progress:0},bubbles:true})));
    return progress => {
      const amount = ease(progress);
      covers.forEach((cover,index) => {
        const left = 25 + index * 25;
        place(cover,index === 1 ? mix(left,25,amount) : left,54);
        fade(cover,index === 1 ? 1 : 1-between(progress,.10,.6));
      });
      reading.style.clipPath = 'inset(0 '+ pct(100*(1-amount)) +' 0 0)';
      fade(reading,between(progress,.23,.55));
      close.disabled = progress < .99;
    };
  }

  function evidenceHighlight(stage,spec) {
    const document = element(stage,'div','pm-evidence-page');
    const rows = spec.labels.map(label => element(document,'p','pm-evidence-row',label));
    element(stage,'b','pm-evidence-heading',spec.before ?? '证据摘录');
    return progress => rows.forEach((row,i) => {
      row.style.setProperty('--pm-highlight', i === spec.active ? pct(100*ease(progress)) : '0%');
    });
  }

  function chapterWheel(stage,spec) {
    const wheel = element(stage,'div','pm-wheel');
    const display = element(stage,'b','pm-wheel-detail',spec.labels[0]);
    const notes = spec.labels.map((label,index) => {
      const labelNode = element(wheel,'span','pm-wheel-label',label);
      const angle = index*360/spec.labels.length;
      labelNode.style.transform = 'translate(-50%,-50%) rotate('+angle+'deg) translateX(119%) rotate('+(-angle)+'deg)';
      return labelNode;
    });
    return progress => {
      const position = progress*(spec.labels.length-1);
      const index = Math.round(position);
      const turn = position * 360/spec.labels.length;
      wheel.style.transform = 'rotate('+(-turn)+'deg)';
      display.textContent = spec.labels[index];
      notes.forEach((note,i) => {
        const angle = i*360/spec.labels.length;
        note.style.transform = 'translate(-50%,-50%) rotate('+angle+'deg) translateX(119%) rotate('+(turn-angle)+'deg)';
        note.classList.toggle('pm-current',i === index);
      });
    };
  }

  function glass(stage,spec) {
    stage.classList.add('pm-glass-stage');
    const cards = spec.labels.map((label,i) => {
      const card = element(stage,'div','pm-glass');
      const text = element(card,'b','',label);
      box(card,10+i*28,30+i*7,25,33);
      return {card,text};
    });
    return progress => cards.forEach(({card,text},i) => {
      const amount = between(progress,i*.15,.61 + i*.15);
      card.style.setProperty('--pm-glass-face',between(amount,.20,.78));
      fade(card,between(amount,0,.32));
      fade(text,between(amount,.48,.94));
    });
  }

  function pressLayout(stage,spec) {
    const image = element(stage,'div','pm-press-picture');
    const silhouette = element(stage,'div','pm-press-person');
    const copy = element(stage,'div','pm-press-copy');
    element(copy,'small','pm-press-kicker',spec.before);
    element(copy,'b','pm-press-heading',spec.after);
    return progress => {
      image.style.transform = 'translateX('+mix(-8,0,ease(progress))+'%)';
      silhouette.style.transform = 'translateX('+mix(-35,0,ease(between(progress,.16,.75)))+'%)';
      fade(silhouette,between(progress,.18,.65));
      fade(copy,between(progress,.42,.89));
    };
  }

  const renderers = {
    'tile-flip':tileFlip, 'slanted-index-expand':slantedIndex, 'ring-scene-handoff':ringHandoff,
    'paper-curl':paperCurl, 'shared-object':sharedObject, 'diagonal-reveal':diagonalReveal,
    'star-drop':dropOpening, 'drop-to-wave':dropOpening, 'paper-curtain':paperCurtain, 'credits-roll':creditsRoll,
    'draw-link-and-frame':drawLinkFrame, 'premise-moves-up':premiseMoves, 'step-ladder':ladder, 'keywords-converge':keywords,
    'winding-timeline':timeline, 'vertical-track':timeline, 'chart-reveal':chartReveal, 'arrows-to-ring':arrowsToRing,
    'paper-fan':paperFan, 'material-focus':materialFocus, 'evidence-highlight':evidenceHighlight, 'chapter-wheel':chapterWheel,
    'liquid-glass':glass, 'press-layout':pressLayout
  };
  const mounted = new WeakMap();
  function mount(stage, spec) {
    if (!Object.hasOwn(renderers,spec.id)) throw new RangeError('Unknown effect: ' + spec.id);
    mounted.get(stage)?.destroy();
    stage.replaceChildren();
    stage.classList.add('pm-stage');
    const previousLabel = stage.getAttribute('aria-label');
    const previousDescription = stage.getAttribute('aria-description');
    stage.setAttribute('aria-label', spec.title ?? spec.id);
    const text = [spec.before,spec.beforeNote,...(spec.labels ?? []),spec.after,spec.afterRight,spec.note].filter(Boolean);
    if (text.length) stage.setAttribute('aria-description',text.join('。'));

    const render = renderers[spec.id](stage,spec);
    let disposed = false;
    const handle = {
      seek(progress) {
        if (disposed || !Number.isFinite(progress)) return;
        const state = clamp(progress);
        stage.dataset.progress = String(state);
        render(state);
      },
      destroy() {
        if (disposed) return;
        disposed = true;
        mounted.delete(stage);
        stage.replaceChildren();
        for (const name of [...stage.classList]) {
          if (name.startsWith('pm-')) stage.classList.remove(name);
        }
        delete stage.dataset.progress;
        if (previousLabel === null) stage.removeAttribute('aria-label');
        else stage.setAttribute('aria-label',previousLabel);
        if (previousDescription === null) stage.removeAttribute('aria-description');
        else stage.setAttribute('aria-description',previousDescription);
      }
    };
    mounted.set(stage, handle);
    handle.seek(0);
    return handle;
  }

  global.PptMotion = Object.freeze({mount});
})(globalThis);

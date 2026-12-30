import {test} from 'node:test';
import assert from 'node:assert/strict';
import {biography} from '../src/biography.js';

test('visual editor formatting and plain text', () => {
  const html=biography('A **bold** name, *journal* and [colleague](https://example.org/staff/).\n\n- One\n- Two\n\n1. First\n2. Last');
  for (const tag of ['<strong>bold</strong>','<em>journal</em>','<ul>','<ol>','<li>One</li>','href="https://example.org/staff/"']) assert.ok(html.includes(tag));
  assert.equal(biography('An ordinary paragraph.\n\nAnother one.'),'<p>An ordinary paragraph.</p>\n<p>Another one.</p>');
});

test('internal links work at the domain and under the GitHub project', () => {
  const source='[work](/research/#paper) [award](awards-and-grants/#awards) [here](#contact) [mail](mailto:a@example.com)';
  for(const base of ['/','/melvin-drent/']) {
    const html=biography(source,base);
    for(const url of [base+'research/#paper',base+'awards-and-grants/#awards','#contact','mailto:a@example.com']) assert.ok(html.includes('href="'+url+'"'));
  }
});

test('pasted HTML stays inert and non-web URLs do not become links', () => {
  const html=biography('<script>alert(1)</script> [test](javascript:alert(1)) [file](file:///tmp/x) [other](//example.com) ![photo](data:text/html,test)');
  assert.doesNotMatch(html,/<script|<img|href=/i);
});

-- Copia de la base de leyes en Postgres (Supabase), para buscar y cruzar datos.
-- La fuente sigue siendo este repositorio: la base lee los archivos públicos y no necesita contraseñas.
create extension if not exists http with schema extensions;
create extension if not exists pg_cron;

create table public.ley (
  id text primary key, nombre text not null, reforma date, url text not null, ficha text not null,
  vigente boolean not null, abrogada boolean not null, datos text not null, actualizado timestamptz not null default now());

create table public.articulo (
  ley text not null references public.ley on delete cascade, et text not null, orden integer not null, lugar text not null, texto text not null,
  derogado boolean not null, dof date, corte text[], primary key (ley, et));
create index articulo_busca on public.articulo using gin (to_tsvector('spanish', left(texto, 200000)));

create table public.transitorio (
  ley text not null references public.ley on delete cascade, orden integer not null, publicado date, titulo text, texto text not null, primary key (ley, orden));

create table public.cambio (
  archivo text primary key, ley text not null, detectado date not null, desde date, reforma_anterior date, reforma date, nueva boolean not null);
create table public.cambio_articulo (
  archivo text not null references public.cambio on delete cascade, et text not null, tipo text not null, dof date, con_nota boolean not null,
  antes text, despues text, primary key (archivo, et));
create index cambio_ley on public.cambio (ley);

create table public.decreto_pendiente (
  codigo bigint primary key, fecha date not null, titulo text not null, url text not null, leyes text[] not null, nuevas text[] not null);

comment on table public.articulo is 'Texto vigente según la Cámara de Diputados. dof es la fecha de la última nota de reforma del artículo, no la de entrada en vigor; corte, las notas sobre sentencias de la SCJN.';
comment on column public.ley.datos is 'Huella del archivo de la ley en el repositorio: si cambia, se vuelve a traer.';
comment on table public.cambio_articulo is 'Texto de cada artículo antes y después de cada cambio.';
comment on table public.decreto_pendiente is 'Decretos publicados en el DOF que la Cámara aún no integra al texto.';

-- cualquiera puede leer; nadie puede escribir desde fuera
do $$ declare t text; begin
  foreach t in array array['ley', 'articulo', 'transitorio', 'cambio', 'cambio_articulo', 'decreto_pendiente'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('create policy lectura on public.%I for select to anon, authenticated using (true)', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
    execute format('grant select on public.%I to anon, authenticated', t);
  end loop;
end $$;

create schema if not exists interno;

create function interno.trae(ruta text) returns jsonb language plpgsql set search_path = '' as $$
declare r record;
begin
  select status, content into r from extensions.http_get('https://raw.githubusercontent.com/andreness/red-leyes-federales-mexico/main/base/' || ruta);
  if r.status <> 200 then raise exception '%: respuesta %', ruta, r.status; end if;
  return r.content::jsonb;
end $$;

-- Trae lo que cambió, hasta «lote» leyes por llamada. -> cuántas leyes faltan
create function interno.sincroniza(lote integer default 40) returns integer language plpgsql set search_path = '' as $$
declare e jsonb; k text; v jsonb; d jsonb; faltan integer;
begin
  perform set_config('http.timeout_msec', '60000', true);
  e := interno.trae('estado.json');
  for k, v in select t.key, t.value from jsonb_each(e->'leyes') t left join public.ley l on l.id = t.key
              where l.datos is distinct from t.value->>'datos' order by t.key limit lote loop
    d := interno.trae('leyes/' || k || '.json');
    delete from public.ley where id = k;
    insert into public.ley values (k, v->>'nombre', (v->>'reforma')::date, v->>'url', v->>'ficha', (v->>'vigente')::boolean, (v->>'abrogada')::boolean, v->>'datos');
    insert into public.articulo
      select k, a->>'et', n, a->>'lugar', a->>'texto', (a->>'derogado')::boolean, (a->>'dof')::date,
             case when a ? 'corte' then array(select jsonb_array_elements_text(a->'corte')) end from jsonb_array_elements(d->'articulos') with ordinality x(a, n);
    insert into public.transitorio
      select k, n, (a->>'publicado')::date, a->>'titulo', (select string_agg(p, E'\n') from jsonb_array_elements_text(a->'texto') p)
      from jsonb_array_elements(d->'transitorios') with ordinality x(a, n) where jsonb_array_length(a->'texto') > 0;
  end loop;
  update public.ley l set ficha = t.value->>'ficha', vigente = (t.value->>'vigente')::boolean, abrogada = (t.value->>'abrogada')::boolean
    from jsonb_each(e->'leyes') t where t.key = l.id
    and (l.ficha, l.vigente, l.abrogada) is distinct from (t.value->>'ficha', (t.value->>'vigente')::boolean, (t.value->>'abrogada')::boolean);
  for v in select x from jsonb_array_elements(interno.trae('cambios/indice.json')) x where not exists (select from public.cambio c where c.archivo = x->>'archivo') loop
    insert into public.cambio values (v->>'archivo', v->>'ley', (v->>'detectado')::date, (v->>'desde')::date, (v->>'reforma_anterior')::date, (v->>'reforma')::date, (v->>'nueva')::boolean);
    d := interno.trae('cambios/' || (v->>'archivo'));
    insert into public.cambio_articulo
      select v->>'archivo', a->>'et', a->>'tipo', (a->>'dof')::date, (a->>'con_nota')::boolean, a->>'antes', a->>'despues' from jsonb_array_elements(d->'articulos') a;
  end loop;
  delete from public.decreto_pendiente where true;
  insert into public.decreto_pendiente
    select (x->>'codigo')::bigint, (x->>'fecha')::date, x->>'titulo', x->>'url', array(select jsonb_array_elements_text(x->'faltan')), array(select jsonb_array_elements_text(x->'nuevas'))
    from jsonb_array_elements(e->'decretos') x;
  select count(*) into faltan from jsonb_each(e->'leyes') t left join public.ley l on l.id = t.key where l.datos is distinct from t.value->>'datos';
  return faltan;
end $$;
revoke all on schema interno from public;
revoke all on all functions in schema interno from public;

-- después de la revisión diaria de GitHub (15:23 UTC, respaldo 17:47 y 21:47); se repite por si tarda o cambian muchas leyes
select cron.schedule('sincroniza-leyes', '5,35 16-23 * * *', 'select interno.sincroniza()');

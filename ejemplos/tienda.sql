-- ============================================================
--  Base de datos de ejemplo de AstroDB: una pequeña tienda.
--  Es la que se usa en todos los ejemplos de la wiki.
--
--  Cárgala con:   astrodb < ejemplos/tienda.sql
--  o, dentro del cliente:   fuente ejemplos/tienda.sql
-- ============================================================

BORRAR BASE DE DATOS SI EXISTE tienda;
CREAR BASE DE DATOS tienda;
USAR tienda;

-- Clientes de la tienda
CREAR TABLA clientes (
  id        ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  nombre    CADENA(100) NO NULO,
  email     CADENA(150) UNICO,
  ciudad    CADENA(50),
  fecha_alta FECHA NO NULO POR DEFECTO '2024-01-01'
);

-- Categorías de productos
CREAR TABLA categorias (
  id      ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  nombre  CADENA(50) NO NULO UNICO
);

-- Productos a la venta
CREAR TABLA productos (
  id            ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  nombre        CADENA(100) NO NULO,
  categoria_id  ENTERO REFERENCIA categorias (id),
  precio        DECIMAL(10,2) NO NULO VERIFICAR (precio >= 0),
  stock         ENTERO NO NULO POR DEFECTO 0
);

-- Pedidos: cada uno pertenece a un cliente
CREAR TABLA pedidos (
  id          ENTERO AUTO_INCREMENTO CLAVE PRIMARIA,
  cliente_id  ENTERO NO NULO,
  fecha       FECHA NO NULO,
  estado      ENUMERADO('pendiente','enviado','entregado') NO NULO POR DEFECTO 'pendiente',
  RESTRICCION fk_pedido_cliente CLAVE FORANEA (cliente_id) REFERENCIA clientes (id) AL ELIMINAR CASCADA
);

-- Líneas de cada pedido: qué productos y cuántos
CREAR TABLA lineas_pedido (
  pedido_id    ENTERO NO NULO,
  producto_id  ENTERO NO NULO,
  cantidad     ENTERO NO NULO VERIFICAR (cantidad > 0),
  precio_unidad DECIMAL(10,2) NO NULO,
  CLAVE PRIMARIA (pedido_id, producto_id),
  CLAVE FORANEA (pedido_id) REFERENCIA pedidos (id) AL ELIMINAR CASCADA,
  CLAVE FORANEA (producto_id) REFERENCIA productos (id)
);

INSERTAR EN clientes (nombre, email, ciudad, fecha_alta) VALORES
  ('Ana García',     'ana@correo.es',    'Madrid',    '2024-01-15'),
  ('Luis Pérez',     'luis@correo.es',   'Sevilla',   '2024-02-03'),
  ('Marta Sánchez',  'marta@correo.es',  'Madrid',    '2024-02-20'),
  ('Jorge Ruiz',     NULO,               'Valencia',  '2024-03-11'),
  ('Lucía Romero',   'lucia@correo.es',  'Barcelona', '2024-04-02'),
  ('Pablo Núñez',    'pablo@correo.es',  NULO,        '2024-05-19');

INSERTAR EN categorias (nombre) VALORES ('Informática'), ('Hogar'), ('Libros'), ('Deportes');

INSERTAR EN productos (nombre, categoria_id, precio, stock) VALORES
  ('Portátil 14"',        1, 799.00, 10),
  ('Ratón inalámbrico',   1,  19.90, 150),
  ('Teclado mecánico',    1,  89.50, 40),
  ('Lámpara de escritorio', 2, 34.95, 25),
  ('Cafetera',            2,  59.00, 0),
  ('Novela "El Quijote"', 3,  12.50, 80),
  ('Libro de SQL',        3,  29.99, 35),
  ('Balón de fútbol',     4,  24.00, 60),
  ('Esterilla de yoga',   NULO, 18.75, 12);

INSERTAR EN pedidos (cliente_id, fecha, estado) VALORES
  (1, '2024-06-01', 'entregado'),
  (1, '2024-06-15', 'enviado'),
  (2, '2024-06-03', 'entregado'),
  (3, '2024-06-10', 'pendiente'),
  (5, '2024-06-12', 'entregado'),
  (3, '2024-07-01', 'enviado');

INSERTAR EN lineas_pedido (pedido_id, producto_id, cantidad, precio_unidad) VALORES
  (1, 1, 1, 799.00),
  (1, 2, 2,  19.90),
  (2, 7, 1,  29.99),
  (3, 6, 3,  12.50),
  (3, 8, 1,  24.00),
  (4, 3, 1,  89.50),
  (4, 2, 1,  19.90),
  (5, 4, 2,  34.95),
  (6, 7, 2,  29.99),
  (6, 6, 1,  12.50);

-- Una vista: el total gastado por cada cliente
CREAR VISTA resumen_clientes COMO
  SELECCIONAR c.nombre, CONTAR(DISTINTO p.id) COMO pedidos,
         SUMAR(l.cantidad * l.precio_unidad) COMO total_gastado
  DE clientes c
  UNIR pedidos p SOBRE p.cliente_id = c.id
  UNIR lineas_pedido l SOBRE l.pedido_id = p.id
  AGRUPAR POR c.nombre;

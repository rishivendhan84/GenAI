import React from 'react';

export default function ProductCard({ title, price, image, handle, available }) {
  const productUrl = `https://www.haircompounds.com/products/${handle}`;

  return (
    <div style={{
      border: '1px solid #e5e5e5',
      borderRadius: '12px',
      overflow: 'hidden',
      background: '#fff',
      marginTop: '8px',
    }}>
      {image && (
        <img
          src={image}
          alt={title}
          style={{
            width: '100%',
            height: '120px',
            objectFit: 'cover',
          }}
          loading="lazy"
        />
      )}
      <div style={{ padding: '12px' }}>
        <div style={{ fontWeight: 600, fontSize: '14px', marginBottom: '4px' }}>
          {title}
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ color: '#C4A77D', fontWeight: 700 }}>{price}</span>
          <span style={{
            fontSize: '11px',
            color: available ? '#22c55e' : '#ef4444',
          }}>
            {available ? 'In Stock' : 'Out of Stock'}
          </span>
        </div>
        <a
          href={productUrl}
          target="_blank"
          rel="noopener noreferrer"
          style={{
            display: 'block',
            marginTop: '8px',
            padding: '8px',
            textAlign: 'center',
            background: '#000',
            color: '#C4A77D',
            borderRadius: '6px',
            textDecoration: 'none',
            fontSize: '13px',
            fontWeight: 600,
          }}
        >
          View Product →
        </a>
      </div>
    </div>
  );
}

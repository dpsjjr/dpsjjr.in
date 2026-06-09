// Single source of truth for all site content. Edit copy/contact here.
// Faithful to the original dpsjjr.in (Wix) site, lightly cleaned up.

export const site = {
  name: 'Dhilson Public School',
  shortName: 'DPS',
  location: 'Jhajjar',
  fullName: 'Dhilson Public School, Jhajjar',
  tagline: 'Changing Futures',
  motto: 'live with faith, pursue knowledge, and act with purpose',
  founded: 1990,

  // Production origin (also set in astro.config `site`).
  url: 'https://www.dpsjjr.in',

  seo: {
    title:
      'Dhilson Public School | Primary School | Dhilson Public School, Jhajjar, Haryana, India',
    description:
      'Dhilson Public School is an english medium pre-nursery upto secondary school. Established in 1990, the school is centrally located in Jhajjar and is among the most prestigious schools in Haryana.',
    keywords: 'delhi, live online dps, pre nursery primary secondary english school',
    googleSiteVerification: 'w8G9dFFnV4M3Ii76Y0dNWlO3E_7-8wlz7GDhefYYx9Y',
  },

  contact: {
    email: 'admissions@dpsjjr.in',
    phone: '9050023834',
    address: 'Rohtak Road, Arya Nagar, Jhajjar, Haryana 124103, India',
    // Components for structured data / map.
    streetAddress: 'Rohtak Road, Arya Nagar',
    addressLocality: 'Jhajjar',
    addressRegion: 'Haryana',
    postalCode: '124103',
    addressCountry: 'IN',
  },

  // Header navigation. Anchors map to section ids on the single page.
  nav: [
    { label: 'Home', href: '#top' },
    { label: 'About', href: '#about' },
    { label: 'Admission', href: '#contact' },
    { label: 'Contact', href: '#contact' },
  ],

  hero: {
    heading: 'DHILSON PUBLIC SCHOOL',
    tagline: 'WHERE EDUCATION MATTERS',
    body:
      "At Dhilson Public School, we know what it takes to enhance our students’ education. " +
      "Our unique approach to learning and top quality faculty makes DPS more than just a school " +
      "— it’s a life experience. We invite you to explore our dynamic and diverse community, " +
      "and stop by for a visit at your convenience.",
  },

  about: {
    heading: 'About Us',
    body:
      'Dhilson Public School provides an enriched learning environment that has helped countless ' +
      'students get ahead. Founded in 1990, the Secondary School is centrally located in Jhajjar ' +
      'and reflects the diverse backgrounds and cultures of the area. We’re extremely proud of our ' +
      'students and staff, who are always eager to learn, create and grow together. Give us a call ' +
      'if you need more information.',
  },

  contactSection: {
    heading:
      "Visitors are always welcome to our school. If there’s anything you’d like to know about our " +
      'programs and curriculum, please get in touch.',
    successMessage: 'Thanks for submitting!',
  },
} as const;

// Contact form field definitions (drives the form UI + server validation).
export const formFields = [
  { name: 'name', label: 'Name', type: 'text', required: true, maxLength: 100, autocomplete: 'name' },
  { name: 'address', label: 'Address', type: 'text', required: true, maxLength: 250, autocomplete: 'street-address' },
  { name: 'email', label: 'Email', type: 'email', required: false, maxLength: 250, autocomplete: 'email' },
  { name: 'phone', label: 'Phone', type: 'tel', required: true, maxLength: 50, autocomplete: 'tel' },
  { name: 'subject', label: 'Subject', type: 'text', required: true, maxLength: 200, autocomplete: 'off' },
  { name: 'message', label: 'Message', type: 'textarea', required: true, maxLength: 2000, autocomplete: 'off' },
] as const;

export type FormFieldName = (typeof formFields)[number]['name'];

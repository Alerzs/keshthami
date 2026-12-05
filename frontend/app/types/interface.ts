import { ReactNode } from "react";

export interface LayoutProps {
  children: ReactNode;
}

export interface DiamondImageProps {
  src: string;
  alt: string;
  sizes: string;
  className: string;
}

export interface CreditCardProps {
  id: number;
  image: string;
  title: string;
  description: string;
  features: string[];
  buttonText: string;
  rotateImage?: boolean;
}

export interface ShopCategory {
  id: number;
  title: string;
  slug: string;
  image: string;
  features: string[];
  color: string;
  textAndActionColor?: string;
}

export interface ShopCardProps {
  category: ShopCategory;
}

export interface ShopProps {
  categories?: ShopCategory[];
}

export interface ContactFormData {
  fullName: string;
  phoneNumber: string;
  description: string;
}

export interface ContactResponse {
  success: boolean;
  message: string;
}

export interface FooterLink {
  id: number;
  title: string;
  href: string;
}

export interface FooterProps {
  phoneNumber?: string;
  consultationHref?: string;
}

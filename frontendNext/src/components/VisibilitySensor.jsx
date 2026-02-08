"use client";

import { useEffect, useRef, useState } from "react";

const VisibilitySensor = ({
  children,
  partialVisibility = false,
  offset = {},
}) => {
  const targetRef = useRef(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const node = targetRef.current;
    if (!node) return;

    if (typeof IntersectionObserver === "undefined") {
      setIsVisible(true);
      return;
    }

    const top = offset?.top ?? 0;
    const right = offset?.right ?? 0;
    const bottom = offset?.bottom ?? 0;
    const left = offset?.left ?? 0;
    const rootMargin = `${top}px ${right}px ${bottom}px ${left}px`;
    const threshold = partialVisibility ? 0.01 : 1;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting || entry.intersectionRatio > 0) {
          setIsVisible(true);
        } else {
          setIsVisible(false);
        }
      },
      { root: null, rootMargin, threshold }
    );

    observer.observe(node);

    return () => {
      observer.disconnect();
    };
  }, [partialVisibility, offset?.top, offset?.right, offset?.bottom, offset?.left]);

  return (
    <div ref={targetRef}>
      {typeof children === "function" ? children({ isVisible }) : children}
    </div>
  );
};

export default VisibilitySensor;
